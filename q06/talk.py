"""Carry specific findings and their scope into a timed, source-linked talk."""
import hashlib,json,os,re,tempfile
from pathlib import Path
import fitz
from pptx import Presentation
from deck_proof import render
from evidence import matches

def require(test,msg):
    if not test:raise ValueError(msg)

def compact(text):return "".join(text.split())

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def bind(spec,pages,assets,paper):
    cfg=spec["talk"]
    require(cfg["audience"].strip() and pages and len(pages)==spec["total"],"use a complete outline and a layout-only template")
    roles=[a["role"] for a in assets]
    require(set(cfg["required_roles"])<=set(roles),"missing required narrative role")
    require(cfg.get("required_closing_kinds"),"specify the kinds of findings and limits needed at the close")
    facts={};rows=[];elapsed=0;carry=set()
    for i,(item,a,page) in enumerate(zip(spec["slides"],assets,pages),1):
        section=item["speak"];secs=section["seconds"]
        require(type(secs)==int and secs>0,"positive speaking time required")
        require(section["cue"].strip() and section["question"].strip(),"add a reading cue and anticipated question")
        require(compact(section["cue"])!=compact(page["slots"].get("0","")),"cue only repeats the slide title")
        for ref in a["evidence"]:
            if "fact" not in ref:continue
            f=ref["fact"];key=f["id"];line=f["line"];quote=ref["quote"]
            require(key.strip() and key not in facts and line.strip(),"duplicate or empty fact")
            require(f["keep"] and all(matches(v,quote) and matches(v,line) for v in f["keep"]),"missing condition, value or qualification")
            for v in re.findall(r"[+−-]?\d+(?:[.]\d+)?(?:[eE][+-]?\d+)?",line):
                require(matches(v,quote),"unsupported number in evidence line")
            if f.get("ordered_terms"):
                for passage in (quote,line):
                    tail=passage
                    for term in f["ordered_terms"]:
                        require(term.strip() and term in tail,"condition or comparison order changed")
                        tail=tail.split(term,1)[1]
            require(f["kind"].strip(),"identify provenance, such as prior work, observation or limitation")
            facts[key]=dict(f,quote=quote,pdf_page=ref["page"],introduced=i)
            if f.get("carry"):carry.add(key)
        shown=section["show"]
        require(shown and len(set(shown))==len(shown) and all(k in facts for k in shown),"unknown, repeated or future evidence")
        if i==len(pages):
            require(carry and carry<=set(shown) and set(cfg["required_closing_kinds"])<={facts[k]["kind"] for k in shown},
                    "closing slide omits a required finding or limitation")
        require(any(facts[k]["introduced"]==i for k in shown) or i==len(pages),"tie each nonclosing page to its own material")
        slot=str(section["slot"])
        require(slot not in page["slots"] and slot!="0","reserve an unused non-title evidence placeholder")
        text="\n".join(f'{facts[k]["line"]}  ({cfg.get("page_label","p.")} {facts[k]["pdf_page"]})' for k in shown)
        page["slots"][slot]=text
        title=page.get("assertion",page["slots"].get("0",""))
        require(title.strip(),"supply a claim or question in the title slot")
        for term in section.get("title_keep",[]):
            require(matches(term,title) and any(matches(term,facts[k]["quote"]) for k in shown),"title lost its source condition or qualifier")
        if "source_contrast" not in page:
            for v in re.findall(r"[+−-]?\d+(?:[.]\d+)?(?:[eE][+-]?\d+)?",title):
                require(any(matches(v,facts[k]["quote"]) for k in shown),"unsupported number in title")
        require(section["answer_from"] in shown,"answer must cite evidence on this page")
        answer=facts[section["answer_from"]]
        clock=f"{elapsed//60:02d}:{elapsed%60:02d}";elapsed+=secs
        stop=f"{elapsed//60:02d}:{elapsed%60:02d}"
        transition=section["transition"]
        require(transition.strip() and compact(transition)!=compact(title),"supply a real transition or closing sentence")
        next_title=pages[i].get("assertion",pages[i]["slots"].get("0","")) if i<len(pages) else ""
        notes=[clock+"–"+stop,*dict.fromkeys([page["notes"],section["cue"],transition])]
        if next_title:notes.append("→ "+next_title)
        notes+=["",section["question"],f'{answer["quote"]}  ({cfg.get("page_label","p.")} {answer["pdf_page"]})']
        page["notes"]="\n".join(x for x in notes if x is not None)
        if "source_contrast" in page:
            page["source_contrast"]["notes"]=page["notes"]
        a.update(claim=title,shown=shown,speaker_window=[clock,stop])
        rows.append(dict(page=i,role=a["role"],speaker=section,title=title,slot=int(slot),visible=text,shown=shown,
                         seconds=secs,start=clock,stop=stop,next_title=next_title,notes=page["notes"]))
    require(elapsed+cfg.get("reserve_seconds",0)<=cfg["seconds"] and cfg.get("reserve_seconds",0)>=0,"talk exceeds time budget")
    return dict(settings=cfg,planned_seconds=elapsed,paper_sha256=digest(paper),facts=facts,pages=rows)

def check_slot(pg,shape,deck,expected,minimum):
    sx,sy=pg.rect.width/deck.slide_width,pg.rect.height/deck.slide_height
    x,y,w,h=shape.left,shape.top,shape.width,shape.height
    box=fitz.Rect(x*sx-1,y*sy-1,(x+w)*sx+1,(y+h)*sy+1)
    chars=[];sizes=[]
    flags=fitz.TEXTFLAGS_RAWDICT & ~fitz.TEXT_PRESERVE_IMAGES
    for block in pg.get_text("rawdict",flags=flags)["blocks"]:
        for line in block.get("lines",[]):
            for span in line["spans"]:
                for c in span["chars"]:
                    if box.contains(fitz.Rect(c["bbox"])) and not c["c"].isspace():
                        chars.append(c["c"]);sizes.append(span["size"])
    text="".join(chars);start=0;used=[]
    for line in expected.splitlines():
        token=compact(line)
        if not token:continue
        pos=text.find(token,start)
        require(pos>=0,"missing or clipped text inside the intended slot: "+line)
        start=pos+len(token);used+=sizes[pos:start]
    require(used and min(used)+.1>=minimum,"rendered type below requested minimum")
    return dict(shape_id=shape.shape_id,minimum_pt=min(used),box_pt=list(box))

def deliver(source,template,out,report):
    require(out.with_suffix(".pdf").resolve()!=Path(report["paper_path"]).resolve(),"do not overwrite source paper")
    require(digest(Path(report["paper_path"]))==report["paper_sha256"],"paper changed after source extraction")
    saved=Presentation(source);pages=report["pages"];floor=report["settings"]["min_pt"]
    require(floor>0 and len(saved.slides)==len(pages),"count or type floor mismatch")
    with tempfile.TemporaryDirectory(dir=out.parent) as t:
        pdf=render(source,Path(t)/"printed")
        with fitz.open(pdf) as doc:
            require(len(doc)==len(pages),"rendered page count differs")
            for row,sl,pg in zip(pages,saved.slides,doc):
                require(sl.notes_slide.notes_text_frame.text==row["notes"],"speaker notes changed after saving")
                expected=report["pictures"][row["page"]-1]
                for picture in expected:
                    hits=[shape for shape in sl.shapes if shape.shape_id==picture["picture_id"]]
                    require(len(hits)==1 and hashlib.sha256(hits[0].image.blob).hexdigest()==picture["sha256"],"paper figure changed after insertion")
                    if picture["caption_id"] is not None:
                        cap=next(shape for shape in sl.shapes if shape.shape_id==picture["caption_id"])
                        require(cap.text==picture["caption"],"editable figure caption changed")
                        picture["caption_check"]=check_slot(pg,cap,saved,cap.text,report["settings"].get("caption_min_pt",0))
                row["layout"]=sl.slide_layout.name
                row["master"]=str(sl.slide_layout.slide_master.part.partname)
                row["title_check"]=check_slot(pg,sl.shapes.title,saved,row["title"],floor)
                row["evidence_check"]=check_slot(pg,sl.placeholders[row["slot"]],saved,row["visible"],floor)
        report.update(template_sha256=digest(template),pptx_sha256=digest(source),pdf_sha256=digest(pdf))
        report.pop("paper_path")
        # Rehearse from the same saved speaker notes, with timing and source detail off the projected slides.
        lines=[report["settings"]["audience"],""]
        for r in pages:
            lines.extend([f'{r["page"]}. {r["title"]}',r["notes"],""])
        out.with_suffix(".speaker.txt").write_text("\n".join(lines))
        out.with_suffix(".talk.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
        os.replace(pdf,out.with_suffix(".pdf"))
