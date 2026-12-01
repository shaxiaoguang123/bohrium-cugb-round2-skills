"""Build a page-indexed Q&A handout from checked source anchors plus live deck content."""
import argparse,json
from pathlib import Path
from pptx import Presentation
from evidence import audit,ppt_text,norm
p=argparse.ArgumentParser();p.add_argument("sources",type=Path);p.add_argument("deck",type=Path);p.add_argument("cards",type=Path);p.add_argument("out",type=Path);p.add_argument("--linked-deck",type=Path,help="write verified cards to reserved backup slides")
p.add_argument("--locked",type=int,nargs="*",default=[])
a=p.parse_args()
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

if a.linked_deck:
    if a.linked_deck.resolve()==a.deck.resolve():raise ValueError("preserve the input deck")
    prepared=set()
    for c in cards:
        link=c.get("navigation")
        if not link:continue
        main=c["page"];back=link["backup_page"]
        if type(back)!=int or not 1<=back<=len(deck.slides) or back==main or back in prepared:
            raise ValueError("each card needs a distinct, existing backup slide")
        if main in a.locked or back in a.locked:raise ValueError("card would change a protected page")
        source=deck.slides[main-1];backup=deck.slides[back-1]
        title=backup.shapes.title;body=backup.placeholders[link["body_slot"]]
        if title is None or title.text!=link["expected_title"] or body.shape_id==title.shape_id or not body.has_text_frame or body.text.strip():
            raise ValueError("backup page is stale or lacks the designated empty content slot")
        for slide,destination,field in [(source,backup,"open"),(backup,source,"return")]:
            guard=link[field]
            button=next((sh for sh in slide.shapes if sh.shape_id==guard["shape_id"]),None)
            if button is None or not button.has_text_frame or not guard["text"].strip() or button.text!=guard["text"]:
                raise ValueError("navigation control no longer matches the workorder")
            if slide==backup and button.shape_id in (title.shape_id,body.shape_id):raise ValueError("return control must be separate")
            if button._element.xpath(".//a:hlinkClick | .//a:hlinkMouseOver"):raise ValueError("control already has an action")
            button.click_action.target_slide=destination
        title.text=c["question"]
        body.text_frame.text=c["answer"]+"\n"+c["limit"]+"\n"+c["source"]["quote"]
        locator={k:v for k,v in c["source"].items() if k!="quote"}
        frame=backup.notes_slide.notes_text_frame
        if frame is None:raise ValueError("backup slide has no editable notes body")
        frame.add_paragraph().text=f"{c['topic']} · P{main} · "+json.dumps(locator,ensure_ascii=False)
        prepared.add(back)
    if not prepared:raise ValueError("no cards assigned to backup slides")
    deck.save(a.linked_deck)
