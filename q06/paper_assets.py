"""Verify excerpt anchors and crop the actual paper before building a slide deck."""
import json,sys,hashlib
from pathlib import Path
import fitz

def norm(text):return " ".join(text.split()).casefold()
paper,plan,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
spec=json.loads(plan.read_text());assets=[];pages=[];doc=fitz.open(paper)
retained=spec["total"]-len(spec["slides"])
if retained<0:raise ValueError("planned slides exceed requested total")
for i,item in enumerate(spec["slides"],retained+1):
    slide={"layout":item["layout"],"slots":item["slots"],"notes":item["notes"],"pictures":[]}
    evidence=[];bound=None
    for j,ref in enumerate(item["evidence"],1):
        number=ref["page"]
        if not isinstance(number,int) or not 1<=number<=len(doc):raise ValueError("invalid physical PDF page")
        page=doc[number-1];q=ref["quote"]
        if not norm(q) or norm(q) not in norm(page.get_text("text")):raise ValueError(f"slide {i}: quote not located on PDF page {number}; inspect OCR or correct locator")
        record=dict(ref,slide=i,pdf=paper.name,page_rotation=page.rotation)
        hits=page.search_for(q)
        record["quote_boxes_displayed"]=[list(rect*page.rotation_matrix) for rect in hits]
        located=None
        if "panel_anchor" in ref:
            from panel_locator import locate_panel
            located=locate_panel(page,ref);record["located_panel"]=located
        if "contrast" in ref:
            if located is None or bound is not None:raise ValueError("one checked primary panel is required for a bound result slide")
            from contrast import build
            bound=build(page,located,ref["contrast"],ref["panel_anchor"]["box"])
            bound["evidence_id"]=f"slide-{i}-ref-{j}"
            record["contrast"]=bound;record["caption"]=bound["caption"]
            if "0" in slide["slots"]:slide["slots"]["0"]=bound["title"]
            slide["assertion"]=bound["title"];slide["notes"]=bound["notes"]
        if "crop" in ref:
            box=fitz.Rect(located["crop"] if located else ref["crop"])
            if box.is_empty or box.is_infinite or not page.rect.contains(box):raise ValueError(f"slide {i}: crop outside page")
            image=f"slide-{i}-evidence-{j}.png";page.get_pixmap(clip=box,dpi=180,alpha=False).save(out/image)
            slot=ref["place"];slide["pictures"].append(dict(slot,file=image))
            if "caption" in ref:slide["pictures"][-1]["caption"]=ref["caption"]
            if "contrast" in ref:slide["pictures"][-1]["caption"]=bound["caption"]
            ident=f"slide-{i}-ref-{j}"
            checksum=hashlib.sha256((out/image).read_bytes()).hexdigest()
            slide["pictures"][-1].update(evidence_id=ident,sha256=checksum)
            record.update(evidence_id=ident,asset_sha256=checksum)
            record["asset"]=image
        evidence.append(record)
    if not evidence:raise ValueError(f"slide {i} missing paper evidence")
    if bound:slide["source_contrast"]=bound
    pages.append(slide);assets.append(dict(slide=i,role=item["role"],claim=bound["title"] if bound else item["claim"],evidence=evidence))
deck={"total":spec["total"],"append":pages}
if "talk" in spec:
    from talk import bind
    deck["talk"]=bind(spec,pages,assets,paper)
    deck["talk"]["paper_path"]=str(paper.resolve())
(out/"deck-plan.json").write_text(json.dumps(deck,ensure_ascii=False,indent=2))
(out/"paper-map.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2))
