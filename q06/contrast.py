"""Build a comparison from two measurements under the same stated source condition."""
from decimal import Decimal
import re
import string
import fitz

NUMBER=r"[+−-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+−-]?[0-9]+)?"
def tidy(s):return " ".join(s.split())
def wording(template, values, required):
    fields=set()
    for literal,field,fmt,conversion in string.Formatter().parse(template):
        if field is None:continue
        if field not in values or fmt or conversion:raise ValueError("use named source tokens without formatting expressions")
        fields.add(field)
    if required-fields:raise ValueError("wording omits source fields: "+", ".join(sorted(required-fields)))
    return template.format_map(values)

def build(page, panel, spec, anchor_box):
    box=fitz.Rect(spec["source_box"])
    if box.is_empty or not page.rect.contains(box) or not any(fitz.Rect(r).contains(box) for r in (panel["crop"],anchor_box)):
        raise ValueError("comparison region must be inside its checked figure or caption")
    words=[]
    for w in page.get_text("words"):
        rect=fitz.Rect(w[:4])*page.rotation_matrix
        if box.contains(rect):words.append(w)
        elif box.intersects(rect):
            overlap=box & rect
            if overlap.width>.6 and overlap.height>.6:raise ValueError("comparison region cuts a source word")
    excerpt=tidy(" ".join(w[4] for w in sorted(words,key=lambda w:(w[5],w[6],w[7]))))
    cond=tidy(spec["condition"]);unit=tidy(spec["unit"]);scope=tidy(spec["scope"])
    if not cond or not unit or not scope:
        raise ValueError("required scope/measurement unit/condition absent from comparison")
    prefix=tidy(spec.get("record_start",cond))
    condition_matches=list(re.finditer(r"(?<![A-Za-z0-9])"+re.escape(prefix),excerpt))
    if cond not in prefix or not prefix or len(condition_matches)!=1:raise ValueError("condition row absent or ambiguous; tighten source_box or record_start")
    row=excerpt[condition_matches[0].end():]
    if spec.get("record_end"):
        stop=tidy(spec["record_end"])
        if not stop or row.count(stop)!=1:raise ValueError("ambiguous or missing record end")
        row=row.split(stop,1)[0]
    if scope not in (prefix+" "+row):raise ValueError("scope missing from this condition row")
    values=dict(figure=panel["figure"],condition=cond,unit=unit,scope=scope,source_page=str(page.number+1))
    numeric={}
    for key in ("test","reference"):
        op=spec[key];name=tidy(op["name"]);lead=tidy(op["prefix"])
        if not name or name not in lead:raise ValueError("operand prefix must identify its source group")
        start_boundary=r"(?<![A-Za-z0-9])" if lead[0].isascii() and lead[0].isalnum() else ""
        pat=start_boundary+re.escape(lead)+r"\s*("+NUMBER+r")\s*"+re.escape(unit)+r"(?![\w/²³⁻−])"
        hits=re.findall(pat,row)
        if len(hits)!=1:raise ValueError(f"{key}: expected one source value with exact unit in condition row")
        values[key]=name;values[key+"_value"]=hits[0];numeric[key]=Decimal(hits[0].replace("−","-"))
    if values["test"]==values["reference"]:raise ValueError("comparison groups must be distinct")
    delta=numeric["test"]-numeric["reference"]
    values["delta"]=format(delta,"f").replace("-","−")
    templates=spec.get("wording",{})
    title=wording(templates.get("title","{condition}: {test} − {reference} = {delta} {unit}"),values,{"condition","test","reference","delta","unit"})
    caption=wording(templates.get("caption","{figure} · {condition}: {test} {test_value} {unit}; {reference} {reference_value} {unit}"),values,{"figure","condition","test","reference","test_value","reference_value","unit"})
    notes=wording(templates.get("notes","Read {test} and {reference} under {condition}. Subtract the reference from the test: {delta} {unit}. Scope: {scope}. See {figure}, p. {source_page}."),values,{"condition","delta","unit","scope","source_page"})
    return dict(source_box=list(box),source_excerpt=excerpt,condition_row=row,formula="test - reference",
                values=values,title=title,caption=caption,notes=notes)
