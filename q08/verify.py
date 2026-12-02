"""Check a case result and its actual artifacts; optionally install a verified draft."""
import argparse,json,os,subprocess,tempfile,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image

def validate_type(value,kind):
    kinds=kind if isinstance(kind,list) else [kind]
    tests={"string":isinstance(value,str),"array":isinstance(value,list),"object":isinstance(value,dict),
           "null":value is None,"boolean":type(value) is bool,"integer":type(value) is int,"number":type(value) in (int,float)}
    return any(tests.get(k,False) for k in kinds)

def artifacts(value):
    if isinstance(value,str):yield value
    elif isinstance(value,list):
        for v in value:yield from artifacts(v)
    elif isinstance(value,dict):
        for k,v in value.items():
            if k in ("path","file","filename","files","artifacts","pdf","png","pptx","svg","preview"):yield from artifacts(v)

def inspect_file(f):
    ext=f.suffix.lower()
    if ext==".svg":
        t=ET.parse(f)
        if t.getroot().tag.split("}")[-1]!="svg" or not any(n.tag.split("}")[-1] in {"text","path","rect","circle","ellipse","polygon","polyline","line","use"} for n in t.getroot().iter()):
            raise ValueError("SVG has no editable text or geometry: "+str(f))
    elif ext==".pptx":
        from pptx import Presentation
        with zipfile.ZipFile(f) as z:
            if z.testzip():raise ValueError("damaged PPTX: "+str(f))
        prs=Presentation(f)
        if not len(prs.slides):raise ValueError("empty presentation")
        for sl in prs.slides:_=sl.slide_layout.name,len(sl.shapes)
        return len(prs.slides)
    elif ext==".pdf":
        try:
            import fitz
        except ImportError:
            import re
            info=subprocess.check_output(["pdfinfo",str(f)],text=True)
            pages=int(re.search(r"(?m)^Pages:\s*(\d+)",info)[1])
        else:
            with fitz.open(f) as doc:
                if not doc.is_pdf:raise ValueError("not a PDF")
                pages=len(doc)
                for pg in doc:pg.get_displaylist()
        if pages<=0:raise ValueError("empty PDF")
        return pages
    elif ext in (".png",".jpg",".jpeg",".tif",".tiff"):
        with Image.open(f) as img:
            if img.format!={".png":"PNG",".jpg":"JPEG",".jpeg":"JPEG",".tif":"TIFF",".tiff":"TIFF"}[ext]:raise ValueError("image suffix does not match format")
            img.verify()
        with Image.open(f) as img:img.load()
    return None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("case",type=Path);p.add_argument("root",type=Path);p.add_argument("files",nargs="*")
    p.add_argument("--draft",type=Path,help="write result.json atomically only after verification")
    p.add_argument("--show-pdf",type=Path,help="projected PDF path relative to output, listed in export_artifact")
    a=p.parse_args()
    case=json.loads(a.case.read_text());root=a.root.resolve()
    r=json.loads((a.draft or root/"result.json").read_text())
    contract=case["output_contract"]
    fields=contract if isinstance(contract,list) else contract.get("required",[] if "properties" in contract else contract.keys())
    missing=set(fields)-set(r)
    if not isinstance(r,dict) or r.get("case_id")!=case["case_id"] or missing:raise ValueError("case_id mismatch or missing fields: "+str(missing))
    if isinstance(contract,dict):
        for field,rule in contract.get("properties",{}).items():
            if field in r and isinstance(rule,dict) and "type" in rule and not validate_type(r[field],rule["type"]):raise ValueError("wrong field type: "+field)
    suffixes={".pptx",".svg",".pdf",".png",".eps",".jpg",".jpeg",".tif",".tiff"}
    seq=list(a.files);by_field={}
    for field in ("editable_source","export_artifact"):
        by_field[field]=[(root/v).resolve() for v in artifacts(r.get(field)) if Path(v).suffix.lower() in suffixes]
        if field in fields and str(r.get("status","")).casefold() in {"success","completed","complete","ok","成功","完成"} and not by_field[field]:
            raise ValueError("completed result must name a real "+field+" or use the actual partial status")
        seq.extend(by_field[field])
    verified={}
    for name in seq:
        f=(root/name).resolve()
        if not f.is_relative_to(root) or not f.is_file() or not f.stat().st_size:raise ValueError("missing or external artifact: "+str(name))
        if f not in verified:verified[f]=inspect_file(f)
    decks=[f for f in by_field["editable_source"] if f.suffix.lower()==".pptx"]
    pdfs=[f for f in by_field["export_artifact"] if f.suffix.lower()==".pdf"]
    if a.show_pdf:
        from pptx import Presentation
        show=(root/a.show_pdf).resolve()
        if len(decks)!=1 or show not in pdfs:raise ValueError("declare one source deck and the projected PDF in export_artifact")
        visible=sum(sl._element.get("show","1") not in ("0","false") for sl in Presentation(decks[0]).slides)
        if visible==0 or verified[show]!=visible:raise ValueError("projected PDF disagrees with the visible page count")
        pdfs=[f for f in pdfs if f!=show]
    if len(decks)==len(pdfs)==1 and verified[decks[0]]!=verified[pdfs[0]]:raise ValueError("deck and PDF page counts disagree; regenerate the preview")
    if a.draft:
        payload=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=root,delete=False) as fp:
            temp=fp.name;fp.write(payload)
        os.replace(temp,root/"result.json")
    print("verified case, declared fields and",len(verified),"artifacts; review scientific content and rendered pages")
if __name__=="__main__":main()
