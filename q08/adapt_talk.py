"""Fit sourced speaker cues to audience and time while retaining required claims."""
import json,sys,math
from pathlib import Path
from pptx import Presentation
src,cfg,out=map(Path,sys.argv[1:]);s=json.loads(cfg.read_text());prs=Presentation(src)
if len(s["pages"])!=len(prs.slides):raise ValueError("plan must match actual slide sequence")
# A story order is an explicit workorder decision; keep every source slide and its part.
order=s.get("delivery_order",list(range(1,len(prs.slides)+1)))
if any(type(i)!=int for i in order) or sorted(order)!=list(range(1,len(prs.slides)+1)):
    raise ValueError("delivery_order must be a permutation of all original page numbers")
for actual,page in zip(prs.slides,s["pages"]):
    if not actual.shapes.title or actual.shapes.title.text!=page["title"]:
        raise ValueError("source page title mismatch before ordering")
new_page={old:i for i,old in enumerate(order,1)}
if any(old not in new_page or new_page[old]!=old for old in s.get("fixed_positions",[])):
    raise ValueError("story order moves a fixed page")
if order!=list(range(1,len(prs.slides)+1)):
    entries=list(prs.slides._sldIdLst)
    for old in order:prs.slides._sldIdLst.append(entries[old-1])
    s["pages"]=[s["pages"][old-1] for old in order]
    s["qa"]=[dict(card,page=new_page[card["page"]]) for card in s["qa"]]
introduced=set(s.get("audience_knows",[]))
for i,page in enumerate(s["pages"],1):
    missing=set(page.get("requires_concepts",[]))-introduced
    if missing:raise ValueError(f"page {i} uses unavailable concepts: {sorted(missing)}")
    introduced.update(page.get("introduces",[]))
available=s["total_seconds"]-s["qa_seconds"]
if s["qa_seconds"]<0 or available<=0:raise ValueError("invalid talk/Q&A budget")
selected=set();lookup={};optional=[];used=0;log=[]
for page,(slide,item) in enumerate(zip(prs.slides,s["pages"]),1):
    if not slide.shapes.title or slide.shapes.title.text!=item["title"]:raise ValueError(f"page {page} title mismatch")
    if not any(c["required"] for c in item["cues"]):raise ValueError("every slide needs a core spoken cue")
    for idx,cue in enumerate(item["cues"]):
        k=cue["id"];sec=cue["seconds"]
        if k in lookup or not cue["source"].strip() or not cue["text"].strip() or type(sec)!=int or sec<=0:raise ValueError("invalid or duplicate cue "+k)
        need=cue.get("requires",[])
        if any(v not in lookup for v in need):raise ValueError("cue prerequisites must appear earlier")
        lookup[k]=cue
        if cue["required"]:
            def take(key):
                if key in selected:return 0
                selected.add(key)
                return lookup[key]["seconds"]+sum(take(v) for v in lookup[key].get("requires",[]))
            used+=take(k)
        else:optional.append(k)
if used>available:raise ValueError(f"core cues require {used}s; budget {available}s; revise scope with evidence retained")
def pending(k,wanted):
    if k in wanted or k in selected:return
    wanted.add(k)
    for v in lookup[k].get("requires",[]):pending(v,wanted)
for k in sorted(optional,key=lambda x:(s["audience"] not in lookup[x].get("audiences",[]),-lookup[x].get("priority",0))):
    if k in selected:continue
    wanted=set();pending(k,wanted)
    cost=sum(lookup[v]["seconds"] for v in wanted)
    if used+cost<=available:selected.update(wanted);used+=cost
rows=[]
for i,(slide,page) in enumerate(zip(prs.slides,s["pages"]),1):
    included=[c for c in page["cues"] if c["id"] in selected]
    for c in page["cues"]:log.append(dict(page=i,id=c["id"],included=c["id"] in selected,source=c["source"],seconds=c["seconds"]))
    frame=slide.notes_slide.notes_text_frame
    if frame is None:raise ValueError(f"page {i} has no notes body")
    old_notes=frame.text
    frame.text="\n".join(c["text"] for c in included)
    rows.append(dict(page=i,seconds=sum(c["seconds"] for c in included),takeaway=page["takeaway"],source="; ".join(dict.fromkeys(c["source"] for c in included)),transition=page.get("transition","")))
    if "introduces" in page or "requires_concepts" in page:
        rows[-1].update(introduces=page.get("introduces",[]),requires_concepts=page.get("requires_concepts",[]))
    if "measured_seconds" in page:
        measured=page["measured_seconds"]
        if type(measured) not in (int,float) or not math.isfinite(measured) or measured<=0:raise ValueError("invalid timed rehearsal")
        unchanged=old_notes==frame.text and order==list(range(1,len(prs.slides)+1))
        rows[-1]["measured_seconds" if unchanged else "source_rehearsal_seconds"]=measured
out.mkdir(parents=True,exist_ok=True)
if (out/"talk.pptx").resolve()==src.resolve():raise ValueError("keep source deck")
prs.save(out/"talk.pptx")
(out/"choices.json").write_text(json.dumps(dict(available=available,used=used,remaining=available-used,cues=log,page_map=[dict(original=old,delivered=i,title=s["pages"][i-1]["title"],slide_id=prs.slides[i-1].slide_id) for i,old in enumerate(order,1)]),ensure_ascii=False,indent=2))
(out/"timing.json").write_text(json.dumps(dict(slides=rows,audience_knows=s.get("audience_knows",[]),total_seconds=s["total_seconds"],qa_seconds=s["qa_seconds"],qa=s["qa"]),ensure_ascii=False,indent=2))
