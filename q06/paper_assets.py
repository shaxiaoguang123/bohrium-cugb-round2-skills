"""Verify excerpt anchors and crop the actual paper before building a slide deck."""
import json,sys,hashlib,math
from evidence import matches
from pathlib import Path
import fitz

def norm(text):return " ".join(text.split()).casefold()
paper,plan,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
spec=json.loads(plan.read_text());assets=[];pages=[];doc=fitz.open(paper)
retained=spec["total"]-len(spec["slides"])
if retained<0:raise ValueError("planned slides exceed requested total")
for i,item in enumerate(spec["slides"],retained+1):
    slide={"layout":item["layout"],"slots":item["slots"],"notes":item["notes"],"pictures":[]}
    evidence=[]
    for j,ref in enumerate(item["evidence"],1):
        number=ref["page"]
        if not isinstance(number,int) or not 1<=number<=len(doc):raise ValueError("invalid physical PDF page")
        page=doc[number-1];q=ref["quote"]
        if not matches(norm(q),norm(page.get_text("text"))):raise ValueError(f"slide {i}: quote not located on PDF page {number}; inspect OCR or correct locator")
        record=dict(ref,slide=i,pdf=paper.name,page_rotation=page.rotation)
        hits=page.search_for(q)
        record["quote_boxes_displayed"]=[list(rect*page.rotation_matrix) for rect in hits]
        if "crop" in ref:
            box=fitz.Rect(ref["crop"])
            if box.is_empty or box.is_infinite or not page.rect.contains(box):raise ValueError(f"slide {i}: crop outside page")
            if "caption_anchor" in ref:
                anchor=ref["caption_anchor"];band=fitz.Rect(anchor["box"]);limit=anchor.get("max_gap_pt",36)
                if band.is_empty or band.is_infinite or not page.rect.contains(band) or not math.isfinite(limit) or limit<0:
                    raise ValueError(f"slide {i}: invalid displayed caption region or allowed gap")
                text=page.get_textbox(band*page.derotation_matrix)
                if not matches(norm(anchor["text"]),norm(text)):
                    raise ValueError(f"slide {i}: caption text not found in its declared source region")
                axis=anchor.get("axis","vertical")
                if axis=="vertical":
                    width=min(box.width,band.width)
                    overlap=max(0,min(box.x1,band.x1)-max(box.x0,band.x0))
                    gap=max(0,box.y0-band.y1,band.y0-box.y1)
                elif axis=="horizontal":
                    width=min(box.height,band.height)
                    overlap=max(0,min(box.y1,band.y1)-max(box.y0,band.y0))
                    gap=max(0,box.x0-band.x1,band.x0-box.x1)
                else:raise ValueError("caption axis must be vertical or horizontal")
                if overlap<.5*width or gap>limit:
                    raise ValueError(f"slide {i}: crop and caption refer to different page regions")
                record["verified_caption"]=dict(text=text.strip(),box=list(band),gap_pt=gap,axis=axis,cross_axis_overlap_pt=overlap)
            image=f"slide-{i}-evidence-{j}.png";page.get_pixmap(clip=box,dpi=180,alpha=False).save(out/image)
            slot=ref["place"];slide["pictures"].append(dict(slot,file=image,evidence_id=f"p{i}-ref{j}"))
            if "caption" in ref:slide["pictures"][-1]["caption"]=ref["caption"]
            record.update(asset=image,evidence_id=f"p{i}-ref{j}",asset_sha256=hashlib.sha256((out/image).read_bytes()).hexdigest())
        evidence.append(record)
    if not evidence:raise ValueError(f"slide {i} missing paper evidence")
    pages.append(slide);assets.append(dict(slide=i,role=item["role"],claim=item["claim"],evidence=evidence))
(out/"deck-plan.json").write_text(json.dumps({"total":spec["total"],"append":pages},ensure_ascii=False,indent=2))
(out/"paper-map.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2))
