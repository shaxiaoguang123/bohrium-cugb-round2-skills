"""Build a page-indexed Q&A handout from checked source anchors plus live deck content."""
import argparse,json
from pathlib import Path
from pptx import Presentation
from evidence import audit,ppt_text,norm
p=argparse.ArgumentParser();p.add_argument("sources",type=Path);p.add_argument("deck",type=Path);p.add_argument("cards",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
cards=json.loads(a.cards.read_text());deck=Presentation(a.deck)
claims=[dict(id=c["id"],source=c["source"],target=dict(page=c["page"],text=c["page_text"])) for c in cards]
report=audit(a.sources.resolve(),claims,a.deck);by_id={c["id"]:c for c in report["claims"]}
lines=[];topics=set()
for c in cards:
    topics.add(c["topic"])
    if not c["question"].strip() or not c["answer"].strip() or not c["limit"].strip():raise ValueError("missing question, answer or scope")
    checked=by_id[c["id"]]
    lines.extend([f"## {c['question']}",f"第 {c['page']} 页 · {c['topic']}",c["answer"],"边界："+c["limit"],"依据："+c["source"]["file"]+" — "+c["source"]["quote"],
                  "核验："+(", ".join(checked["issues"]) or "已定位；核对论断强度"),""])
a.out.mkdir(parents=True,exist_ok=True)
(a.out/"questions.md").write_text("\n\n".join(lines))
(a.out/"qa-check.json").write_text(json.dumps(dict(report,topics=sorted(topics)),ensure_ascii=False,indent=2))
if report["review_ids"]:raise SystemExit("repair unresolved question cards")
