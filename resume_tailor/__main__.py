import argparse
import json
import sys
from pathlib import Path
from .core import digest, pdf_text, read, validate, verify_text
from .render import BUILTINS,CATALOG,build
from .workflow import tailor,review,apply_review,compare


def main(argv=None):
    parser=argparse.ArgumentParser(prog="resume-tailor",description="Local resume customization and review")
    subs=parser.add_subparsers(dest="cmd",required=True)
    subs.add_parser("templates",help="List original layouts and source-file adapters")
    def command(name,desc,paths):
        item=subs.add_parser(name,help=desc)
        for flag in paths.split():
            item.add_argument("--"+flag,required=True,type=Path)
        return item
    draft=command("tailor","Create a job draft and evidence plan","master jd out")
    draft.add_argument("--ai",action="store_true",help="Send master and JD to Gemini for rewriting")
    render=command("build","Export editable Word and PDF","master out")
    render.add_argument("--template",default="chronicle",choices=[*BUILTINS,*CATALOG])
    render.add_argument("--source",type=Path,help="User-provided native Word layout")
    render.add_argument("--photo",type=Path)
    render.add_argument("--max-pages",type=int,default=1)
    rs=command("review","Request an independent Gemini sentence review","master pdf jd out")
    rs.add_argument("--analysis",type=Path)
    app=command("apply","Apply selected reviewed sentences to a new master","master review out")
    app.add_argument("--accept",nargs="+",required=True)
    command("compare","Compare two real PDFs against a JD in both orders with Gemini","baseline final jd out")
    command("verify","Check the Word/PDF pair and read back the current master","master folder")
    args=parser.parse_args(argv)
    try:
        if args.cmd=="templates":
            for name in BUILTINS: print(f"{name:24} included")
            for name,row in CATALOG.items(): print(f"{name:24} local source required | {row['name']} | {row['sha256']}")
        elif args.cmd=="tailor":tailor(args.master,args.jd,args.out,args.ai)
        elif args.cmd=="build":build(args.master,read(args.master),args.template,args.source,args.photo,args.out,args.max_pages)
        elif args.cmd=="review": review(args.master,args.pdf,args.jd,args.out,args.analysis)
        elif args.cmd=="apply": apply_review(args.master,args.review,args.accept,args.out)
        elif args.cmd=="compare": compare(args.baseline,args.final,args.jd,args.out)
        else:
            receipt=read(args.folder/"build.json")
            paths={"master":args.master,"docx":args.folder/"resume.docx","pdf":args.folder/"resume.pdf"}
            if any(receipt[k]!=digest(p) for k,p in paths.items()):raise ValueError("File differs from build record")
            pages=pdf_text(paths["pdf"]);verify_text(validate(read(args.master)),"\n".join(pages))
            print(json.dumps({"status":"verified","pages":len(pages)}))
    except (ValueError,TypeError,KeyError,OSError,RuntimeError) as error:
        parser.exit(1,str(error)+"\n")
    return 0


if __name__=="__main__":
    sys.exit(main())
