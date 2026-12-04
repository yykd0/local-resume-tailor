"""Job-specific drafting, independent review, revision and blind comparison."""
import base64
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import secrets
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .core import digest, export_pair, normalized, pdf_text, read, save, validate, verify_text
from .sentences import sentence_locations, sentence_rows


def prompt(name):
    return (Path(__file__).with_name("prompts") / (name + ".txt")).read_text(encoding="utf-8")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def gemini(instruction, parts):
    key, model = os.getenv("GEMINI_API_KEY"), os.getenv("GEMINI_MODEL")
    if not key or not model:
        raise ValueError("Set GEMINI_API_KEY and GEMINI_MODEL for this optional online step")
    if not re.fullmatch(r"[\w.-]+", model):
        raise ValueError("Specify a Gemini model ID without a path")
    body = {"systemInstruction": {"parts":[{"text":instruction}]},
            "contents":[{"role":"user", "parts":parts}], "generationConfig":{"responseMimeType":"application/json"}}
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + quote(model) + ":generateContent"
    req = Request(url, json.dumps(body, ensure_ascii=False).encode(), {"Content-Type":"application/json", "x-goog-api-key":key})
    try:
        with build_opener(NoRedirect()).open(req,timeout=300) as reply:
            raw = json.load(reply)
    except HTTPError as error:
        raise ValueError(f"Gemini returned HTTP {error.code}") from None
    candidates = raw.get("candidates", [])
    if len(candidates) != 1 or candidates[0].get("finishReason") != "STOP":
        raise ValueError("Incomplete model response")
    text = "".join(p.get("text","") for p in candidates[0]["content"]["parts"] if not p.get("thought"))
    answer = json.loads(text)
    if not isinstance(answer, dict):
        raise ValueError("Expected a JSON object")
    return answer


def terms(text):
    lower = text.casefold()
    words = re.findall(r"[a-z0-9]+", lower)
    for group in re.findall(r"[\u3400-\u9fff]+", lower):
        words.extend(group[i:i+2] for i in range(max(1,len(group)-1)))
    return set(words) - {"the","and","with","for","to","of","in","a","an"}


def tailor(master_path, jd, folder, online=False):
    master = validate(read(master_path))
    job = jd.read_text(encoding="utf-8-sig").strip()
    if not job:
        raise ValueError("Empty job description")
    rows = sentence_rows(master)
    if online:
        body = {"master":master, "job":job, "sentences":rows}
        answer = gemini(prompt("tailor"), [{"text":json.dumps(body,ensure_ascii=False)}])
        plan = answer["requirements"]
        if not isinstance(plan,list) or not plan:
            raise ValueError("The draft needs a job analysis")
        for item in plan:
            if not item.get("jd_phrase") or normalized(item["jd_phrase"]) not in normalized(job):
                raise ValueError("Requirement missing from job description")
        draft = validate(answer["master"])
        if (draft["name"],draft["contact"]) != (master["name"],master["contact"]):
            raise ValueError("Draft changed candidate identity")
    else:
        job_terms = terms(job)
        draft = deepcopy(master)
        for section in draft["sections"]:
            for entry in section["entries"]:
                entry["bullets"].sort(key=lambda b:len(terms(b) & job_terms),reverse=True)
        requirements = [v.strip() for v in re.split(r"[\n。；;]+",job) if v.strip()]
        plan = []
        for requirement in requirements:
            overlap = [(len(terms(requirement)&terms(r["quote"])), r["id"]) for r in rows]
            hits = [idx for n,idx in sorted(overlap,key=lambda a:-a[0]) if n][:3]
            plan.append({"jd_phrase":requirement, "candidate_evidence_ids":hits})
    def write(stage):
        save(stage/"master.json",draft)
        save(stage/"analysis.json",{"mode":"gemini" if online else "offline_word_overlap",
                                   "source_master":digest(master_path),"jd":digest(jd),"requirements":plan})
    export_pair(folder,write)


def text_field(value):
    return isinstance(value, str) and bool(value.strip())


def check_review(answer, master, job):
    rows = {row["id"]:row["quote"] for row in sentence_rows(master)}
    findings = answer.get("findings")
    if not isinstance(findings,list) or len(findings)!=len(rows):
        raise ValueError("Incomplete sentence coverage")
    seen=set()
    for f in findings:
        idx=f["id"]
        if idx not in rows or idx in seen or f.get("quote")!=rows[idx]:
            raise ValueError("Unbound sentence")
        seen.add(idx)
        if f.get("severity") not in ("low","medium","high") or not text_field(f.get("comment")):
            raise ValueError("Missing severity or comment")
        dims=f.get("dimensions")
        if not isinstance(dims,list) or not dims or not all(x in {f"D{i}" for i in range(1,9)} for x in dims):
            raise ValueError("Invalid review dimensions")
        if f.get("action")=="revise":
            if not text_field(f.get("replacement")) or normalized(f["replacement"])==normalized(rows[idx]):
                raise ValueError("Missing replacement")
        elif f.get("action")!="keep" or f.get("replacement") is not None:
            raise ValueError("Invalid review action")
    gaps=answer.get("gaps")
    if not isinstance(gaps,list) or not gaps:
        raise ValueError("Missing job coverage assessment")
    for row in gaps:
        if not text_field(row.get("jd_phrase")) or normalized(row["jd_phrase"]) not in normalized(job):
            raise ValueError("Unknown job requirement")
        ids=row.get("evidence_ids")
        if row.get("coverage") not in ("supported","partial","gap") or not isinstance(ids,list) or any(x not in rows for x in ids):
            raise ValueError("Invalid coverage evidence")
        if row["coverage"]=="supported" and not ids:
            raise ValueError("Supported requirement missing evidence")
    if not isinstance(answer.get("structure"),list) or not isinstance(answer.get("priorities"),list) or not answer["priorities"]:
        raise ValueError("Incomplete structural review")


def review(master_path,pdf,jd,output,analysis=None):
    master=validate(read(master_path))
    job=jd.read_text(encoding="utf-8-sig").strip()
    if not job: raise ValueError("Empty job description")
    text="\n".join(pdf_text(pdf))
    verify_text(master,text)
    data={"job":job,"resume_pdf_text":text,"sentences":sentence_rows(master)}
    if analysis:
        data["analysis"]=read(analysis)
        if data["analysis"].get("jd") != digest(jd):
            raise ValueError("Analysis belongs to a different job")
    answer=gemini(prompt("review"),[{"text":json.dumps(data,ensure_ascii=False)}])
    check_review(answer,master,job)
    save(output,{"master":digest(master_path),"pdf":digest(pdf),"jd":digest(jd),"model":os.environ["GEMINI_MODEL"],"review":answer})


def apply_review(master_path,receipt,accepted,output):
    master=validate(read(master_path));report=read(receipt)
    if report["master"]!=digest(master_path):raise ValueError("Review belongs to a different master")
    choices=set(accepted)
    edits={r["id"]:r for r in report["review"]["findings"] if r["action"]=="revise"}
    if not choices or not choices<=edits.keys():raise ValueError("Choose available revision IDs")
    slots=[(e["bullets"],i) for s in master["sections"] for e in s["entries"] for i in range(len(e["bullets"]))]
    for row,index,offset in reversed(list(sentence_locations(master))):
        if row["id"] in choices:
            edit=edits[row["id"]];bullets,i=slots[index]
            if edit["quote"]!=row["quote"] or not text_field(edit.get("replacement")):
                raise ValueError("Invalid revision")
            bullets[i]=bullets[i][:offset]+edit["replacement"]+bullets[i][offset+len(row["quote"]):]
    save(output,master)


def check_round(answer,job,texts):
    reqs=answer.get("requirements")
    if not isinstance(reqs,list) or not reqs:raise ValueError("Missing comparison requirements")
    for r in reqs:
        if not text_field(r.get("jd_phrase")) or normalized(r["jd_phrase"]) not in normalized(job):
            raise ValueError("Comparison cites an unknown requirement")
        for key in ("A","B"):
            cited=r.get(key.lower()+"_quote")
            if not isinstance(cited,str) or (cited and normalized(cited) not in normalized(texts[key])):
                raise ValueError("Comparison cites missing resume text")
        if r.get("winner") not in ("A","B","tie") or (r["winner"]!="tie" and not r[r["winner"].lower()+"_quote"]):
            raise ValueError("Requirement winner lacks evidence")
    for item in answer.get("only_in",[]):
        side=item.get("version"); q=item.get("quote")
        if side not in texts or not text_field(q) or normalized(q) not in normalized(texts[side]):
            raise ValueError("Unverified unique evidence")
        if normalized(q) in normalized(texts["B" if side=="A" else "A"]):
            raise ValueError("Evidence is present in both versions")
    for k in ("hierarchy","readability","balance"):
        item=answer.get("visual",{}).get(k,{})
        if item.get("winner") not in ("A","B","tie") or not text_field(item.get("reason")):
            raise ValueError("Missing visual judgment")
    overall=answer["overall"]
    if overall.get("winner") not in ("A","B","tie") or overall.get("confidence") not in ("low","medium","high") or not text_field(overall.get("reason")):
        raise ValueError("Missing overall judgment")


def compare(baseline,final,jd,output):
    job=jd.read_text(encoding="utf-8-sig").strip()
    if not job:raise ValueError("Empty job description")
    files={"baseline":baseline,"final":final}
    if digest(baseline)==digest(final): raise ValueError("Choose two different PDFs")
    texts={k:"\n".join(pdf_text(v)) for k,v in files.items()}
    order=["baseline","final"]
    if secrets.randbelow(2): order.reverse()
    rounds=[];picks=[]
    for pair in [order,order[::-1]]:
        mapping=dict(zip(("A","B"),pair))
        parts=[{"text":job}]
        for label,version in mapping.items():
            data=base64.b64encode(files[version].read_bytes()).decode()
            parts.extend([{"text":"Resume "+label},{"inlineData":{"mimeType":"application/pdf","data":data}},{"text":texts[version]}])
        result=gemini(prompt("compare"),parts)
        check_round(result,job,{k:texts[v] for k,v in mapping.items()})
        decision=result["overall"]
        picks.append(mapping.get(decision["winner"],"tie") if decision["confidence"]!="low" else "uncertain")
        rounds.append({"assignment":mapping,"review":result})
    verdict=picks[0] if picks[0]==picks[1] else "uncertain"
    save(output,{"jd":digest(jd),"baseline":digest(baseline),"final":digest(final),"model":os.environ["GEMINI_MODEL"],"verdict":verdict,"rounds":rounds})
