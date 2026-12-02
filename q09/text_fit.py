"""Fit approved edits by observing the real template's PDF render."""
import math
import os
import re
import tempfile
import unicodedata
from collections import Counter
from copy import deepcopy
from pathlib import Path

import fitz

from deck_proof import render

NUMBER = re.compile(r"[+−-]?(?:\d+(?:[.,]\d+)*|[.]\d+)(?:[eE][+−-]?\d+)?%?")

def compact(text):
    return "".join(c for c in unicodedata.normalize("NFKC",text)
                   if not c.isspace() and c not in "\u00ad\u200b")

def observe(page, shape, slide_size, floor):
    # Match graphemes inside this slot rather than finding a duplicate phrase elsewhere on the page.
    sx,sy=page.rect.width/slide_size[0],page.rect.height/slide_size[1]
    x,y,w,h=shape.left,shape.top,shape.width,shape.height
    box=fitz.Rect(x*sx,y*sy,(x+w)*sx,(y+h)*sy)
    region=fitz.Rect(box.x0-1.5,box.y0-1.5,box.x1+1.5,box.y1+1.5)
    letters=[];sizes=[]
    for block in page.get_text("rawdict",flags=fitz.TEXTFLAGS_RAWDICT & ~fitz.TEXT_PRESERVE_IMAGES)["blocks"]:
        for line in block.get("lines",[]):
            for span in line["spans"]:
                for char in span["chars"]:
                    if not region.contains(fitz.Rect(char["bbox"])):continue
                    token=compact(char["c"])
                    letters.extend(token);sizes.extend([span["size"]]*len(token))
    text="".join(letters);min_seen=None;missing=[];cursor=0
    for para in shape.text_frame.paragraphs:
        # Individual lines allow automatic wrapping, explicit soft breaks and native bullets.
        for runline in para.text.split("\v"):
            wanted=compact(runline)
            if not wanted:continue
            pos=text.find(wanted,cursor)
            if pos<0:missing.append(runline);continue
            taken=min(sizes[pos:pos+len(wanted)])
            min_seen=taken if min_seen is None else min(min_seen,taken)
            cursor=pos+len(wanted)
    return dict(fits=not missing and min_seen is not None and min_seen+.2>=floor,
                slot_pt=list(box),smallest_pt=min_seen,minimum_pt=floor,missing_or_clipped=missing)

def fit_and_render(deck, jobs, out):
    for job in jobs:
        cfg=job["policy"];floor=cfg["min_pt"]
        if type(floor) not in (float,int) or not math.isfinite(floor) or floor<=0:raise ValueError("positive point-size floor required")
        job.update(original=job["shape"].text,attempt=0,history=[])
        for alt in cfg.get("alternatives",[]):
            if not all(isinstance(alt.get(k),str) and alt[k].strip() for k in ("text","source","reason")):
                raise ValueError("each approved wording needs text, source and reason")
            if Counter(NUMBER.findall(alt["text"]))!=Counter(NUMBER.findall(job["original"])):
                raise ValueError("approved wording changes quantitative tokens")
            if any(phrase not in job["original"] or phrase not in alt["text"] for phrase in cfg.get("keep",[])):
                raise ValueError("approved wording loses a protected term, unit or qualifier")
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        t=Path(temp);source=t/out.name
        round_number=0
        while True:
            round_number+=1
            deck.save(source);pdfpath=render(source,t/f"render-{round_number}")
            with fitz.open(pdfpath) as pdf:
                if len(pdf)!=len(deck.slides):raise ValueError("PDF page count differs from deck")
                failures=[]
                for job in jobs:
                    check=observe(pdf[job["page"]-1],job["shape"],(deck.slide_width,deck.slide_height),job["policy"]["min_pt"])
                    job["history"].append(dict(check,variant=job["attempt"]))
                    if not check["fits"]:failures.append(job)
            if not failures:
                os.replace(pdfpath,out.with_suffix(".pdf"));os.replace(source,out);break
            for job in failures:
                cfg=job["policy"];n=job["attempt"];alts=cfg.get("alternatives",[])
                if n>=len(alts):raise ValueError(f"page {job['page']} shape {job['shape'].shape_id}: text outside slot, unreadable or below font floor; revise layout/wording")
                sh=job["shape"]
                if sh._element.xpath('.//a:hlinkClick | .//a:rPr[@baseline] | .//a:fld'):
                    raise ValueError("rich text with links, fields or baselines needs an explicitly formatted variant")
                if not n:
                    notes=deck.slides[job["page"]-1].notes_slide.notes_text_frame
                    if notes is None:raise ValueError("speaker notes missing: cannot preserve full source text")
                    notes.add_paragraph().text=job["original"]
                frame=sh.text_frame;first=frame.paragraphs[0]
                style=deepcopy(first.runs[0]._r.rPr) if first.runs else None
                frame.clear();run=frame.paragraphs[0].add_run();run.text=alts[n]["text"]
                if style is not None:run._r.insert(0,style)
                job["attempt"]+=1
    return [dict(page=j["page"],shape_id=j["shape"].shape_id,original=j["original"],final=j["shape"].text,
                 chosen=j["policy"]["alternatives"][j["attempt"]-1] if j["attempt"] else None,rounds=j["history"]) for j in jobs]
