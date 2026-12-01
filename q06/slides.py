"""Inspect a native presentation, make exact run edits, or append template layouts."""
import argparse,json,hashlib
from pathlib import Path
from pptx import Presentation
p=argparse.ArgumentParser();p.add_argument("input",type=Path);p.add_argument("plan",type=Path,nargs="?");p.add_argument("out",type=Path,nargs="?");a=p.parse_args()
prs=Presentation(a.input)
if not a.plan:
    print(json.dumps({"layouts":[{"index":i,"name":l.name,"slots":[[s.placeholder_format.idx,s.name] for s in l.placeholders]} for i,l in enumerate(prs.slide_layouts)],"slides":[{"page":n,"layout":s.slide_layout.name,"shapes":[[x.shape_id,x.name,x.text if x.has_text_frame else ""] for x in s.shapes]} for n,s in enumerate(prs.slides,1)]},ensure_ascii=False));raise SystemExit
plan=json.loads(a.plan.read_text())
for change in plan.get("edits",[]):
    page=change["page"]
    if not 1<=page<=len(prs.slides):raise ValueError("page out of range")
    shape=next(x for x in prs.slides[page-1].shapes if x.shape_id==change["shape_id"])
    matches=[r for para in shape.text_frame.paragraphs for r in para.runs if r.text==change["old"]]
    if len(matches)!=1:raise ValueError("ambiguous/stale run; inspect runs and split edit")
    matches[0].text=change["new"]
locations=[]
for item in plan.get("append",[]):
    slide=prs.slides.add_slide(prs.slide_layouts[item["layout"]])
    for idx,text in item["slots"].items():slide.placeholders[int(idx)].text=text
    for pic in item.get("pictures",[]):
        from pptx.util import Inches
        from pptx.util import Pt
        from PIL import Image
        path=a.plan.parent/pic["file"];x,y=Inches(pic["x"]),Inches(pic["y"])
        bw=Inches(pic["width"]);bh=Inches(pic["height"]) if "height" in pic else prs.slide_height-y
        with Image.open(path) as im:iw,ih=im.size
        caption=pic.get("caption");caption_h=Inches(pic.get("caption_height",.32)) if caption else 0
        if min(bw,bh-caption_h)<=0 or min(x,y)<0 or x+bw>prs.slide_width or y+bh>prs.slide_height:raise ValueError("image/caption slot outside slide")
        scale=min(bw/iw,(bh-caption_h)/ih);pw,ph=round(iw*scale),round(ih*scale)
        shp=slide.shapes.add_picture(str(path),x+(bw-pw)//2,y,pw,ph)
        loc=dict(page=len(prs.slides),picture_shape=shp.shape_id,image_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        if pic.get("evidence_id"):
            loc["evidence_id"]=pic["evidence_id"]
            if any(v["evidence_id"]==loc["evidence_id"] for v in locations):raise ValueError("duplicate picture evidence ID")
            locations.append(loc)
        if caption:
            box=slide.shapes.add_textbox(x,y+ph,bw,caption_h)
            loc.update(caption_shape=box.shape_id,caption=caption)
            box.text_frame.text=caption;box.text_frame.paragraphs[0].font.size=Pt(pic.get("caption_pt",11))
    slide.notes_slide.notes_text_frame.text=item["notes"]
if len(prs.slides)!=plan["total"]:raise ValueError("slide count differs from workorder")
if not a.out or a.out.resolve()==a.input.resolve():raise ValueError("use separate output file")
prs.save(a.out)

if locations:
    saved=Presentation(a.out)
    for loc in locations:
        shapes={sh.shape_id:sh for sh in saved.slides[loc["page"]-1].shapes}
        if hashlib.sha256(shapes[loc["picture_shape"]].image.blob).hexdigest()!=loc["image_sha256"]:
            raise ValueError("embedded image differs from cited source crop")
        if "caption_shape" in loc and shapes[loc["caption_shape"]].text!=loc["caption"]:
            raise ValueError("saved figure caption does not match its plan")
    a.out.with_suffix(".picture-map.json").write_text(json.dumps(locations,ensure_ascii=False,indent=2))
