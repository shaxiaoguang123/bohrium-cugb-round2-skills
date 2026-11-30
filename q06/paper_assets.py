"""Verify excerpt anchors and crop the actual paper before building a slide deck."""
import json,sys
from pathlib import Path
import fitz

def norm(text):return " ".join(text.split()).casefold()
paper,plan,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
spec=json.loads(plan.read_text());assets=[];pages=[];doc=fitz.open(paper)
for i,item in enumerate(spec["slides"],1):
    slide={"layout":item["layout"],"slots":item["slots"],"notes":item["notes"],"pictures":[]}
    evidence=[]
    for j,ref in enumerate(item["evidence"],1):
        number=ref["page"]
        if not isinstance(number,int) or not 1<=number<=len(doc):raise ValueError("invalid physical PDF page")
        page=doc[number-1];q=ref["quote"]
        if not norm(q) or norm(q) not in norm(page.get_text("text")):raise ValueError(f"slide {i}: quote not located on PDF page {number}; inspect OCR or correct locator")
        record=dict(ref,slide=i,pdf=paper.name)
        if "crop" in ref:
            if page.rotation:raise ValueError("normalize page rotation before specifying crop coordinates")
            box=fitz.Rect(ref["crop"])
            if box.is_empty or box.is_infinite or not page.rect.contains(box):raise ValueError(f"slide {i}: crop outside page")
            image=f"slide-{i}-evidence-{j}.png";page.get_pixmap(clip=box,dpi=180,alpha=False).save(out/image)
            slot=ref["place"];slide["pictures"].append(dict(file=image,x=slot["x"],y=slot["y"],width=slot["width"]))
            record["asset"]=image
        evidence.append(record)
    if not evidence:raise ValueError(f"slide {i} missing paper evidence")
    pages.append(slide);assets.append(dict(slide=i,role=item["role"],claim=item["claim"],evidence=evidence))
(out/"deck-plan.json").write_text(json.dumps({"total":spec["total"],"append":pages},ensure_ascii=False,indent=2))
(out/"paper-map.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2))
