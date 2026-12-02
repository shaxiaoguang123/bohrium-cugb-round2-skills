"""Inspect a native presentation, make exact run edits, or append template layouts."""
import argparse,json
from pathlib import Path
from pptx import Presentation
p=argparse.ArgumentParser();p.add_argument("input",type=Path);p.add_argument("plan",type=Path,nargs="?");p.add_argument("out",type=Path,nargs="?");a=p.parse_args()
prs=Presentation(a.input)
if not a.plan:
    print(json.dumps({"masters":[{"index":j,"layouts":[{"index":i,"name":l.name,"slots":[[ph.placeholder_format.idx,ph.name] for ph in l.placeholders]} for i,l in enumerate(m.slide_layouts)]} for j,m in enumerate(prs.slide_masters)],"layouts":[{"index":i,"name":l.name,"slots":[[s.placeholder_format.idx,s.name] for s in l.placeholders]} for i,l in enumerate(prs.slide_layouts)],"slides":[{"page":n,"layout":s.slide_layout.name,"shapes":[[x.shape_id,x.name,x.text if x.has_text_frame else ""] for x in s.shapes]} for n,s in enumerate(prs.slides,1)]},ensure_ascii=False));raise SystemExit
plan=json.loads(a.plan.read_text())
for change in plan.get("edits",[]):
    page=change["page"]
    if not 1<=page<=len(prs.slides):raise ValueError("page out of range")
    shape=next(x for x in prs.slides[page-1].shapes if x.shape_id==change["shape_id"])
    matches=[r for para in shape.text_frame.paragraphs for r in para.runs if r.text==change["old"]]
    if len(matches)!=1:raise ValueError("ambiguous/stale run; inspect runs and split edit")
    matches[0].text=change["new"]
for item in plan.get("append",[]):
    slide=prs.slides.add_slide(prs.slide_layouts[item["layout"]])
    for idx,text in item["slots"].items():slide.placeholders[int(idx)].text=text
    for pic in item.get("pictures",[]):
        from pptx.util import Inches
        slide.shapes.add_picture(str(a.plan.parent/pic["file"]),Inches(pic["x"]),Inches(pic["y"]),width=Inches(pic["width"]))
    slide.notes_slide.notes_text_frame.text=item["notes"]
if len(prs.slides)!=plan["total"]:raise ValueError("slide count differs from workorder")
if not a.out or a.out.resolve()==a.input.resolve():raise ValueError("use separate output file")
prs.save(a.out)
