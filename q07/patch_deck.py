"""Apply workorder spans to native text or table cells; protect unedited content."""
import json,sys
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn

src,plan,out=map(Path,sys.argv[1:])
if src.resolve()==out.resolve():raise ValueError("use new output path")
prs=Presentation(src);edits=json.loads(plan.read_text());changes=[]
initial={i:s._element.xml for i,s in enumerate(prs.slides,1)}
for e in edits:
    i=e["page"]
    if not 1<=i<=len(prs.slides) or not e["reason"].strip():raise ValueError("invalid edit scope")
    sl=prs.slides[i-1]
    if e.get("target")=="notes":
        if not sl.has_notes_slide or sl.notes_slide.notes_text_frame is None:raise ValueError("no existing speaker notes to patch")
        frame=sl.notes_slide.notes_text_frame
    else:
        shape=next(s for s in sl.shapes if s.shape_id==e["shape_id"])
        if "cell" in e:
            row,col=e["cell"]
            if row<0 or col<0:raise ValueError("negative table cell")
            frame=shape.table.cell(row,col).text_frame
        else:frame=shape.text_frame
    para=e["paragraph"]
    if para<0:raise ValueError("negative paragraph")
    p=frame.paragraphs[para]
    runs=p.runs;old_text="".join(r.text for r in runs)
    if old_text!=p.text:raise ValueError("field or soft break in paragraph; handle its XML explicitly")
    old=e["old"];new=e["new"];start=e.get("start")
    if not old or any(x in new for x in "\r\n\v"):raise ValueError("use a single nonempty source span")
    if start is None:
        if old_text.count(old)!=1:raise ValueError("ambiguous span; specify verified start")
        start=old_text.index(old)
    if start<0 or old_text[start:start+len(old)]!=old:raise ValueError("stale edit")
    stop=start+len(old);offset=0;covered=[]
    for r in runs:
        end=offset+len(r.text)
        if offset<stop and end>start:covered.append((r,offset,end))
        offset=end
    styles=[r._r.find(qn("a:rPr")) for r,_,_ in covered]
    if any(r is not None and len(r.xpath(".//a:hlinkClick | .//a:hlinkMouseOver")) for r in styles):raise ValueError("linked text requires explicit link-preserving review")
    for j,(r,lo,hi) in enumerate(covered):
        prefix=r.text[:max(0,start-lo)];suffix=r.text[max(0,stop-lo):]
        r.text=prefix+(new if j==0 else "")+suffix
    if p.text!=old_text[:start]+new+old_text[stop:]:raise ValueError("post-edit text mismatch")
    changes.append(dict(e,before=old_text,after=p.text,affected_runs=len(covered)))
# A sync group is an explicit contract supplied by the case authoring agent, not a
# global text replacement. Confirm all requested surfaces were present and updated.
groups={}
for change in changes:
    if "sync_group" in change:groups.setdefault(change["sync_group"],[]).append(change)
for key,group in groups.items():
    expected=set(group[0]["required_surfaces"])
    actual={c["surface_id"] for c in group}
    if len(actual)!=len(group) or actual!=expected or any(set(c["required_surfaces"])!=expected for c in group):
        raise ValueError("incomplete or duplicate synchronized edits: "+key)
prs.save(out);saved=Presentation(out);edited={e["page"] for e in edits}
for i,s in enumerate(saved.slides,1):
    if i not in edited and initial[i]!=s._element.xml:raise ValueError(f"unexpected change on page {i}")
out.with_suffix(".changes.json").write_text(json.dumps(changes,ensure_ascii=False,indent=2))
