"""Build timed speaker cue sheets and flag missing evidence, transitions and Q&A."""
import json,sys
from pathlib import Path
from pptx import Presentation
deck=Presentation(sys.argv[1]);plan=json.loads(Path(sys.argv[2]).read_text())
rows=plan["slides"];issues=[];elapsed=0;lines=[]
if [r["page"] for r in rows]!=list(range(1,len(deck.slides)+1)):raise ValueError("plan page sequence does not match the actual deck")
def clock(s):return f"{s//60:02d}:{s%60:02d}"
if plan["total_seconds"]<=0 or plan["qa_seconds"]<0:raise ValueError("invalid time budget")
for slide,row in zip(deck.slides,rows):
    page=row["page"];duration=row["seconds"]
    if not isinstance(duration,int) or duration<=0:raise ValueError("invalid duration for page "+str(page))
    notes=slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
    if not notes or not row["source"].strip() or not row["takeaway"].strip():issues.append(f"page {page}: missing notes, takeaway or source")
    if page<len(rows) and not row.get("transition"):issues.append(f"page {page}: missing transition")
    lines.extend([f"## {clock(elapsed)}–{clock(elapsed+duration)} · Page {page}",row["takeaway"],notes,"来源 "+row["source"],row.get("transition",""),""])
    elapsed+=duration
lines.append("## Q&A")
for qa in plan.get("qa",[]):
    if qa["page"] not in range(1,len(rows)+1) or not all(qa.get(k,"").strip() for k in ("question","answer","source")):issues.append("Q&A missing page, source or answer")
    lines.extend([qa["question"],qa["answer"],f"Page {qa['page']} · {qa['source']}",""])
if not plan.get("qa"):issues.append("no Q&A prepared")
delta=elapsed+plan["qa_seconds"]-plan["total_seconds"]
if delta:issues.append(f"talk plus Q&A differs from target by {delta:+d} seconds")
out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
(out/"rehearsal.md").write_text("\n\n".join(lines))
(out/"time-audit.json").write_text(json.dumps(dict(talk_seconds=elapsed,qa_seconds=plan["qa_seconds"],delta_seconds=delta,review=issues),ensure_ascii=False,indent=2))
