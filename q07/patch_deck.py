"""Apply source-bound local edits to native slide text, notes and tables."""
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter
from decimal import Decimal
from difflib import SequenceMatcher
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn


def source_value(plan_path, spec):
    match=spec["match"]
    if not match:raise ValueError("provide the actual unique source key")
    path=plan_path.parent/spec["csv"]
    with path.open(encoding="utf-8-sig",newline="") as stream:
        rows=[(index,row) for index,row in enumerate(csv.DictReader(stream),1)
              if all(row[field]==value for field,value in match.items())]
    if len(rows)!=1:raise ValueError(f"source key matched {len(rows)} data rows")
    index,row=rows[0]
    value=row[spec["field"]]
    if not Decimal(value.replace("−","-")).is_finite():raise ValueError("source is not a finite number")
    unit=row[spec["unit_field"]] if "unit_field" in spec else ""
    if "unit" in spec and spec["unit"]!=unit:raise ValueError("source unit differs from workorder")
    return dict(file=spec["csv"],sha256=hashlib.sha256(path.read_bytes()).hexdigest(),record=index,
                match=match,field=spec["field"],value=value,unit=unit)


def patch(paragraph, old, new, start, numeric_guard=False):
    text=paragraph.text
    if not old or any(c in new for c in "\r\n\v"):raise ValueError("use one nonempty source span")
    if start is None:
        if text.count(old)!=1:raise ValueError("ambiguous or missing span; inspect paragraph and offsets")
        start=text.index(old)
    end=start+len(old)
    if type(start)!=int or start<0 or text[start:end]!=old:raise ValueError("stale edit")
    if numeric_guard:
        for hit in re.finditer(r"[+−-]?(?:[0-9]+(?:[.,][0-9]+)*|[.][0-9]+)(?:[eE][+−-]?[0-9]+)?",text):
            if hit.start()<start<hit.end() or hit.start()<end<hit.end():
                raise ValueError("bound edit selects only part of a numeric token")
    # Fields and soft breaks retain their offsets. Edits elsewhere in the same paragraph are safe.
    run_for={r._r:i for i,r in enumerate(paragraph.runs)};owners=[]
    for el in paragraph._p.content_children:
        owners.extend([run_for.get(el)]*len(el.text))
    span=owners[start:end]
    if None in span:raise ValueError("workorder targets a field or line break; use a separate edit")
    runs=paragraph.runs
    styles={i:(etree.tostring(runs[i]._r.rPr,method="c14n",exclusive=True) if runs[i]._r.rPr is not None else b"") for i in set(span)}
    fragments={i:[] for i in span}
    for op,a,b,c,d in SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
        if op=="delete":continue
        if op=="equal" or (op=="replace" and b-a==d-c):
            for owner,letter in zip(span[a:b],new[c:d]):fragments[owner].append(letter)
        elif op=="replace":
            if len({styles[i] for i in span[a:b]})!=1:raise ValueError("ambiguous rewrite across different inline styles; split the edit")
            fragments[span[a]].append(new[c:d])
        else:
            left=span[a-1] if a>0 else None;right=span[a] if a<len(span) else None
            owner=left if left is not None else right
            if left is not None and right is not None and styles[left]!=styles[right]:
                if old[a-1].isdigit() and not old[a].isdigit() and new[c:d].replace(".","").isdigit():owner=left
                elif old[a].isdigit() and not old[a-1].isdigit() and new[c:d].replace(".","").isdigit():owner=right
                else:raise ValueError("insertion at inline-style boundary requires a narrower edit")
            fragments[owner].append(new[c:d])
    for i,parts in fragments.items():
        run=runs[i];lo=owners.index(i);hi=lo+len(run.text)
        replacement=run.text[:max(0,start-lo)]+"".join(parts)+run.text[max(0,end-lo):]
        if replacement==run.text:continue
        if run._r.xpath(".//a:hlinkClick | .//a:hlinkMouseOver"):raise ValueError("changing linked text requires explicit hyperlink review")
        run.text=replacement
    if paragraph.text!=text[:start]+new+text[end:]:raise ValueError("post-edit text mismatch")
    return dict(before=text,after=paragraph.text,affected_runs=len(fragments))


def main():
    src,plan,out=map(Path,sys.argv[1:])
    if src.resolve()==out.resolve():raise ValueError("keep the original deck")
    prs=Presentation(src);request=json.loads(plan.read_text());changes=[]
    if isinstance(request,list):request={"edits":request}
    edits=request["edits"];locked=set(request.get("locked_pages",[]))
    if any(type(i)!=int or not 1<=i<=len(prs.slides) for i in locked):raise ValueError("invalid locked page")
    bindings={name:source_value(plan,spec) for name,spec in request.get("sources",{}).items()}
    if len({e.get("id") for e in edits if "id" in e})!=sum("id" in e for e in edits):raise ValueError("duplicate edit ID")
    for name,spec in request.get("sources",{}).items():
        targets=spec["targets"];actual=[e.get("id") for e in edits if e.get("binding")==name]
        if not targets or Counter(targets)!=Counter(actual) or len(set(targets))!=len(targets):
            raise ValueError("incomplete or duplicate bound targets: "+name)
    original={i:sl._element.xml for i,sl in enumerate(prs.slides,1)}
    for e in edits:
        i=e["page"]
        if type(i)!=int or not 1<=i<=len(prs.slides) or i in locked or not e["reason"].strip():
            raise ValueError("locked page or invalid edit scope")
        slide=prs.slides[i-1]
        if e.get("target")=="notes":
            if not slide.has_notes_slide or slide.notes_slide.notes_text_frame is None:raise ValueError("missing speaker notes")
            frame=slide.notes_slide.notes_text_frame
        else:
            sh=next((s for s in slide.shapes if s.shape_id==e["shape_id"]),None)
            if sh is None or e.get("expect_name",sh.name)!=sh.name:raise ValueError("stale shape ID/name")
            if "cell" in e:
                row,col=e["cell"]
                if min(row,col)<0 or sh.table.cell(row,col).is_spanned:raise ValueError("invalid/spanned table cell")
                frame=sh.table.cell(row,col).text_frame
            else:frame=sh.text_frame
        idx=e["paragraph"]
        if type(idx)!=int or not 0<=idx<len(frame.paragraphs):raise ValueError("invalid paragraph")
        new=e["new"];source=None
        if "binding" in e:
            source=bindings[e["binding"]]
            if new.count("{value}")!=1:raise ValueError("a bound edit needs exactly one {value} placeholder")
            new=new.replace("{value}",source["value"]).replace("{unit}",source["unit"])
        result=patch(frame.paragraphs[idx],e["old"],new,e.get("start"),source is not None)
        if source and source["unit"] and source["unit"] not in result["after"]:
            header=e.get("unit_header")
            if "cell" not in e or not header or min(header)<0 or source["unit"] not in sh.table.cell(*header).text:
                raise ValueError("bound measurement unit missing from edited text or declared column header")
        changes.append(dict(e,**result,resolved_value=new,source_record=source))
    # Verify the saved model before replacing a previous usable deliverable.
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        staged=Path(temp)/"review.pptx";prs.save(staged);saved=Presentation(staged)
        if len(saved.slides)!=len(prs.slides):raise ValueError("page count mismatch")
        untouched=set(original)-{e["page"] for e in edits}
        for i in untouched:
            if saved.slides[i-1]._element.xml!=original[i]:raise ValueError(f"unexpected change on page {i}")
        os.replace(staged,out)
    out.with_suffix(".changes.json").write_text(json.dumps(changes,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
