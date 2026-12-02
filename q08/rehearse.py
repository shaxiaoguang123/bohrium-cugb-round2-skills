"""Build timed speaker cue sheets and flag missing evidence, transitions and Q&A."""
import json,sys,math,hashlib
from pathlib import Path
from pptx import Presentation
deck=Presentation(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text())
introduced=set();narrative=[];
observations=[];actual_elapsed=0
rows=plan["slides"];issues=[];elapsed=0;lines=[]
routed=plan.get("route_mode",False)
if routed and plan.get("deck_sha256")!=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest():
    raise ValueError("the saved deck changed since planning; regenerate its route and rehearse again")
all_pages=list(range(1,len(deck.slides)+1))
visible=[i for i,slide in enumerate(deck.slides,1) if slide._element.get("show") not in ("0","false","off")] if routed else all_pages
if [r["page"] for r in rows]!=visible:raise ValueError("plan page sequence does not match actual live deck")
if routed and plan["backup_pages"]!=[n for n in all_pages if n not in visible]:raise ValueError("backup timing map disagrees with hidden pages")
def clock(s):return f"{s//60:02d}:{s%60:02d}"
if plan["total_seconds"]<=0 or plan["qa_seconds"]<0:raise ValueError("invalid time budget")
for row in rows:
    slide=deck.slides[row["page"]-1]
    page=row["page"];duration=row["seconds"]
    if not isinstance(duration,int) or duration<=0:raise ValueError("invalid duration for page "+str(page))
    notes=slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
    if not notes or not row["source"].strip() or not row["takeaway"].strip():issues.append(f"page {page}: missing notes, takeaway or source")
    if page!=visible[-1] and not row.get("transition"):issues.append(f"page {page}: missing transition")
    lines.extend([f"## {clock(elapsed)}–{clock(elapsed+duration)} · Page {page}",row["takeaway"],notes,"来源 "+row["source"],row.get("transition",""),""])
    # Only call a duration measured when the user supplies an actual timed rehearsal.
    if "measured_seconds" in row:
        sec=row["measured_seconds"]
        if type(sec) not in (int,float) or not math.isfinite(sec) or sec<=0:raise ValueError("invalid rehearsal observation")
        actual_elapsed+=sec
        observations.append(dict(page=page,planned=duration,measured=sec,delta_seconds=sec-duration))
        lines.extend([f"试讲实测 {sec:g}s（计划 {duration}s，差值 {sec-duration:+g}s）",""])
    # Check prerequisites in actual presentation order, allowing explicit audience prior knowledge.
    prereqs=set(row.get("requires_concepts",[]))
    unknown=sorted(prereqs-introduced-set(plan.get("audience_knows",[])))
    if unknown:issues.append(f"page {page}: concept used before introduction: "+", ".join(unknown))
    concepts=row.get("introduces",[])
    if concepts or prereqs:
        narrative.append(dict(page=page,introduces=concepts,requires=sorted(prereqs),unintroduced=unknown))
    introduced.update(concepts)
    slide_text=" ".join(sh.text for sh in slide.shapes if sh.has_text_frame)
    if notes and " ".join(notes.split())==" ".join(slide_text.split()):issues.append(f"page {page}: notes repeat visible copy; add evidence interpretation and transition")
    elapsed+=duration
lines.append("## Q&A")
for qa in plan.get("qa",[]):
    if qa["page"] not in all_pages or not all(qa.get(k,"").strip() for k in ("question","answer","source")):issues.append("Q&A missing page, source or answer")
    lines.extend([qa["question"],qa["answer"],f"Page {qa['page']} · {qa['source']}"+(f" · Backup page {qa['backup_page']}" if "backup_page" in qa else ""),""])
if not plan.get("qa"):issues.append("no Q&A prepared")
delta=elapsed+plan["qa_seconds"]-plan["total_seconds"]
if delta>0 or (delta and not routed):issues.append(f"talk plus Q&A differs from target by {delta:+d} seconds")
out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
(out/"rehearsal.md").write_text("\n\n".join(lines))
audit=dict(talk_seconds=elapsed,qa_seconds=plan["qa_seconds"],delta_seconds=delta,review=issues)
if routed:
    audit.update(goal=plan["goal"],main_pages=visible,backup_pages=plan["backup_pages"],planned_buffer_seconds=max(0,-delta),
                 script_sha256=plan["script_sha256"],measurement_status=plan["measurement_status"],observation_source=plan.get("observation_source"))
if narrative:audit["concept_sequence"]=narrative
if observations:
    audit["measured_pages"]=observations
    audit["overrun_pages"]=[r["page"] for r in observations if r["delta_seconds"]>0]
    audit["missing_measurements"]=sorted(set(visible)-{r["page"] for r in observations})
    if not audit["missing_measurements"]:
        audit["measured_talk_seconds"]=actual_elapsed
        audit["measured_delta_including_reserved_qa"]=actual_elapsed+plan["qa_seconds"]-plan["total_seconds"]
(out/"time-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
