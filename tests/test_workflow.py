"""Offline contract tests for public drafting, reviews and release checks."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from resume_tailor.core import digest,read,save,validate,verify_text
from resume_tailor.sentences import sentence_rows
from resume_tailor.workflow import apply_review,check_review,check_round,compare,tailor
from resume_tailor.render import CATALOG
from resume_tailor.native_text_layouts import LAYOUTS
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


SAMPLE={"name":"Example","contact":"Example City","sections":[{"title":"Experience","kind":"exp","entries":[
    {"title":"Demo lab","date":"2025","bullets":["Filed notes. Tested samples.","Tracked deliveries."]}]}]}
JD="Track deliveries"
def response():
    rows=sentence_rows(SAMPLE)
    findings=[dict(id=r["id"],quote=r["quote"],action="keep",comment="Specific action",dimensions=["D2"],severity="low") for r in rows]
    findings[1].update(action="revise",replacement="Tested reference samples.")
    return dict(findings=findings,gaps=[dict(jd_phrase=JD,coverage="supported",evidence_ids=[rows[-1]["id"]])],
                structure=[],priorities=["Check the first bullet"])


def comparison(winner,a,b):
    return {"requirements":[{"jd_phrase":JD,"winner":winner,"a_quote":a,"b_quote":b}],
            "only_in":[],"visual":{k:{"winner":"tie","reason":"Both readable"} for k in ("hierarchy","balance","readability")},
            "overall":{"winner":winner,"reason":"Specific evidence","confidence":"high"}}


def tiny_pdf(path,word):
    writer=PdfWriter();page=writer.add_blank_page(width=300,height=300)
    font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
    page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):writer._add_object(font)})})
    content=DecodedStreamObject();content.set_data(f"BT /F1 12 Tf 30 200 Td ({word}) Tj ET".encode())
    page[NameObject("/Contents")]=writer._add_object(content)
    writer.write(path)


class WorkflowTests(unittest.TestCase):
    def test_adapters_registered(self):
        self.assertEqual(set(CATALOG),set(LAYOUTS))
        self.assertEqual(len(CATALOG),20)

    def test_offline_draft(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp);save(d/"m.json",SAMPLE);(d/"jd").write_text("deliveries",encoding="utf-8")
            with patch("resume_tailor.workflow.gemini",side_effect=AssertionError("offline")):
                tailor(d/"m.json",d/"jd",d/"draft")
            draft=read(d/"draft/master.json")
            self.assertEqual(draft["sections"][0]["entries"][0]["bullets"][0],"Tracked deliveries.")
            with self.assertRaises(ValueError):tailor(d/"m.json",d/"jd",d/"draft")

    def test_revise_specific_sentence(self):
        answer=response();check_review(answer,SAMPLE,JD)
        with TemporaryDirectory() as tmp:
            d=Path(tmp);save(d/"m.json",SAMPLE)
            save(d/"r.json",{"master":digest(d/"m.json"),"review":answer})
            apply_review(d/"m.json",d/"r.json",["1.1.1.2"],d/"new.json")
            self.assertEqual(read(d/"new.json")["sections"][0]["entries"][0]["bullets"][0],"Filed notes. Tested reference samples.")
            with self.assertRaises(ValueError):apply_review(d/"new.json",d/"r.json",["1.1.1.2"],d/"bad.json")

    def test_incomplete_reviews(self):
        for field in ("gaps","priorities"):
            r=response();del r[field]
            with self.assertRaises(ValueError):check_review(r,SAMPLE,JD)
        r=response();r["findings"][0]["dimensions"]=[]
        with self.assertRaises(ValueError):check_review(r,SAMPLE,JD)

    def test_invalid_comparison_quote(self):
        with self.assertRaises(ValueError):check_round(comparison("A","absent","B"),JD,{"A":"A","B":"B"})

    def test_blind_order_is_reversed(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp);tiny_pdf(d/"one.pdf","First");tiny_pdf(d/"two.pdf","Second")
            (d/"jd").write_text(JD,encoding="utf-8")
            def fake(_,parts):
                a,b=parts[3]["text"].strip(),parts[6]["text"].strip()
                return comparison("A" if a=="Second" else "B",a,b)
            with patch("resume_tailor.workflow.gemini",side_effect=fake),patch.dict("os.environ",{"GEMINI_MODEL":"fixture"}):
                compare(d/"one.pdf",d/"two.pdf",d/"jd",d/"comparison.json")
            report=read(d/"comparison.json")
            self.assertEqual(report["verdict"],"final")
            self.assertNotEqual(report["rounds"][0]["assignment"],report["rounds"][1]["assignment"])

    def test_missing_pdf_field(self):
        with self.assertRaises(ValueError):verify_text(validate(SAMPLE),"Example")
