"""Inspect a native presentation, make exact run edits, or append template layouts."""
import argparse,json,hashlib
from pathlib import Path
from pptx import Presentation
p=argparse.ArgumentParser();p.add_argument("input",type=Path);p.add_argument("plan",type=Path,nargs="?");p.add_argument("out",type=Path,nargs="?");a=p.parse_args()
prs=Presentation(a.input)
if not a.plan:
    print(json.dumps({"layouts":[{"index":i,"name":l.name,"slots":[[s.placeholder_format.idx,s.name] for s in l.placeholders]} for i,l in enumerate(prs.slide_layouts)],"slides":[{"page":n,"layout":s.slide_layout.name,"shapes":[[x.shape_id,x.name,x.text if x.has_text_frame else ""] for x in s.shapes]} for n,s in enumerate(prs.slides,1)]},ensure_ascii=False));raise SystemExit
plan=json.loads(a.plan.read_text())
if "talk" in plan:
    if plan.get("edits"):raise ValueError("use whole-talk mode only for creation")
    titles=[s.shapes.title.text if s.shapes.title else "" for s in prs.slides]
    if titles!=plan["talk"]["settings"].get("remove_examples",[]):raise ValueError("confirm all sample titles or use a layout-only template")
    for entry in list(prs.slides._sldIdLst):
        prs.part.drop_rel(entry.rId);prs.slides._sldIdLst.remove(entry)
for change in plan.get("edits",[]):
    page=change["page"]
    if not 1<=page<=len(prs.slides):raise ValueError("page out of range")
    shape=next(x for x in prs.slides[page-1].shapes if x.shape_id==change["shape_id"])
    matches=[r for para in shape.text_frame.paragraphs for r in para.runs if r.text==change["old"]]
    if len(matches)!=1:raise ValueError("ambiguous/stale run; inspect runs and split edit")
    matches[0].text=change["new"]
bound_pages=[];talk_pictures=[]
for item in plan.get("append",[]):
    slide=prs.slides.add_slide(prs.slide_layouts[item["layout"]])
    for idx,text in item["slots"].items():slide.placeholders[int(idx)].text=text
    verified=[]
    if "assertion" in item:
        if not slide.shapes.title:raise ValueError("source-bound result requires an editable title slot")
        slide.shapes.title.text=item["assertion"]
    for pic in item.get("pictures",[]):
        from pptx.util import Inches
        from pptx.util import Pt
        from PIL import Image
        path=a.plan.parent/pic["file"];x,y=Inches(pic["x"]),Inches(pic["y"])
        bw=Inches(pic["width"]);bh=Inches(pic["height"]) if "height" in pic else prs.slide_height-y
        if pic.get("sha256") and hashlib.sha256(path.read_bytes()).hexdigest()!=pic["sha256"]:
            raise ValueError("evidence asset differs from source extraction")
        with Image.open(path) as im:iw,ih=im.size
        caption=pic.get("caption");caption_h=Inches(pic.get("caption_height",.32)) if caption else 0
        if min(bw,bh-caption_h)<=0 or min(x,y)<0 or x+bw>prs.slide_width or y+bh>prs.slide_height:raise ValueError("image/caption slot outside slide")
        scale=min(bw/iw,(bh-caption_h)/ih);pw,ph=round(iw*scale),round(ih*scale)
        picture=slide.shapes.add_picture(str(path),x+(bw-pw)//2,y,pw,ph)
        if caption:
            box=slide.shapes.add_textbox(x,y+ph,bw,caption_h)
            box.text_frame.text=caption;box.text_frame.paragraphs[0].font.size=Pt(pic.get("caption_pt",11))
        if pic.get("evidence_id"):
            verified.append(dict(id=pic["evidence_id"],picture_id=picture.shape_id,sha256=pic["sha256"],caption_id=box.shape_id if caption else None,caption=caption))
    talk_pictures.append(verified)
    slide.notes_slide.notes_text_frame.text=item["notes"]
    if "source_contrast" in item:
        bound_pages.append(dict(page=len(prs.slides),title_id=slide.shapes.title.shape_id,contrast=item["source_contrast"],pictures=verified))
if len(prs.slides)!=plan["total"]:raise ValueError("slide count differs from workorder")
if not a.out or a.out.resolve()==a.input.resolve():raise ValueError("use separate output file")
if not bound_pages and "talk" not in plan:
    prs.save(a.out)
else:
    import tempfile,os
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        staged=Path(tmp)/"review.pptx";prs.save(staged);reopened=Presentation(staged)
        for row in bound_pages:
            sl=reopened.slides[row["page"]-1];shapes={sh.shape_id:sh for sh in sl.shapes};c=row["contrast"]
            if shapes[row["title_id"]].text!=c["title"] or sl.notes_slide.notes_text_frame.text!=c["notes"]:
                raise ValueError("source-bound title or speaker notes lost at save")
            records=[r for r in row["pictures"] if r["id"]==c["evidence_id"]]
            if len(records)!=1:raise ValueError("source-bound picture must occur once")
            r=records[0]
            if hashlib.sha256(shapes[r["picture_id"]].image.blob).hexdigest()!=r["sha256"] or shapes[r["caption_id"]].text!=c["caption"]:
                raise ValueError("source-bound picture or caption differs at save")
        if "talk" in plan:
            from talk import deliver
            plan["talk"]["pictures"]=talk_pictures
            deliver(staged,a.input,a.out,plan["talk"])
        os.replace(staged,a.out)
    if bound_pages:a.out.with_suffix(".bound.json").write_text(json.dumps(bound_pages,ensure_ascii=False,indent=2))
