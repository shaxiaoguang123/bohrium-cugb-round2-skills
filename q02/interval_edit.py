"""Repair a vertical estimate and asymmetric whisker using old/new keyed CSV records."""
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import re
from string import Formatter

from lxml import etree as E


def number(value):
    try:
        v=Decimal(str(value).strip().replace("−","-"))
    except (InvalidOperation,ValueError) as exc:
        raise ValueError(f"invalid scalar coordinate or data value: {value!r}") from exc
    if not v.is_finite():
        raise ValueError("nonfinite coordinates or observations are unsupported")
    return v


def close(actual, expected):
    return abs(actual-expected) <= Decimal(".025")


def serialized(value):
    return format(value.normalize(),"f") if value else "0"


def read_record(root, name, op):
    path=(root/name).resolve()
    if not path.is_relative_to(root):
        raise ValueError("record outside source directory")
    where,cols=op["where"],op["columns"]
    if not where or not all(str(v).strip() for v in where.values()):
        raise ValueError("supply nonempty original observation keys")
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        fields=reader.fieldnames or []
        if len(set(fields))!=len(fields) or not (set(where)|set(cols.values())) <= set(fields):
            raise ValueError("missing or ambiguous source columns")
        hits=[(i,row) for i,row in enumerate(reader,1) if all(row[k]==value for k,value in where.items())]
    if len(hits)!=1:
        raise ValueError("expected one matching source record in "+str(name))
    i,row=hits[0]
    if row[cols["unit"]]!=op["unit"] or row[cols["kind"]]!=op["kind"] or not op["unit"] or not op["kind"]:
        raise ValueError("source unit or uncertainty definition differs from workorder")
    values={key:number(row[cols[key]]) for key in ("value","low","high")}
    if not values["low"]<=values["value"]<=values["high"]:
        raise ValueError("source interval does not contain its estimate")
    return values,dict(file=name,record=i,where=where,values={k:str(v) for k,v in values.items()},
                       unit=op["unit"],kind=op["kind"],sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def apply_interval(lookup, node, op, root):
    space=lookup[op["space"]]
    group=lookup[op["group"]]
    if E.QName(group).localname!="g" or E.QName(node).localname!="circle":
        raise ValueError("choose the original observation group and native circle")
    targets=[node,*(lookup[op[k]] for k in ("stem","low_cap","high_cap","readout"))]
    if len(set(targets))!=len(targets) or any(group not in item.iterancestors() for item in targets):
        raise ValueError("marks and readout must be distinct and part of the same observation")
    center,stem,low,high,readout=targets
    if any(E.QName(obj).localname!="line" for obj in (stem,low,high)) or E.QName(readout).localname not in ("text","tspan") or len(readout):
        raise ValueError("use native whisker/cap lines and the specific editable readout text or tspan")
    def text(obj):
        return "".join(obj.itertext()).strip()
    def coord(obj,key):
        return number(obj.get(key))
    tickids=op["ticks"]
    if len(tickids)<3 or len({t["mark"] for t in tickids})!=len(tickids) or len({t["label"] for t in tickids})!=len(tickids):
        raise ValueError("declare at least three distinct original linear-axis ticks and labels")
    # CSS can override native SVG geometry; reject unsupported coordinate rules.
    geometry=re.compile(r"(?:^|[;{])\s*(?:transform|x|y|cx|cy|x[12]|y[12])\s*:",re.I)
    for css in space.getroottree().xpath("//*[local-name()='style']"):
        if geometry.search("".join(css.itertext())):
            raise ValueError("CSS controls coordinate or transform; inspect computed SVG geometry first")
    refs=[]
    for tick in tickids:
        mark,caption=lookup[tick["mark"]],lookup[tick["label"]]
        if E.QName(mark).localname!="line" or E.QName(caption).localname not in ("text","tspan") or not close(coord(mark,"y1"),coord(mark,"y2")) or coord(mark,"x1")==coord(mark,"x2"):
            raise ValueError("each tick needs its horizontal source line and numeric label")
        refs.append((number(text(caption)),coord(mark,"y1"),coord(caption,"y")))
    unit_title=lookup[op["unit_label"]]
    if not re.search(r"(?<!\w)"+re.escape(op["unit"])+r"(?!\w)",text(unit_title)):
        raise ValueError("visible axis unit disagrees with the source record")
    kind_title=lookup[op["kind_label"]]
    if text(kind_title)!=op["kind"]:
        raise ValueError("visible interval definition differs from the source record")
    frame_nodes=targets+[unit_title,kind_title]+[lookup[t[k]] for t in tickids for k in ("mark","label")]
    for obj in frame_nodes:
        current=obj
        while current is not None and current is not space:
            if current.get("transform") or geometry.search(current.get("style","")) or any(E.QName(ch).localname in ("animate","animateTransform","set") for ch in current if isinstance(ch.tag,str)):
                raise ValueError("objects use an uncalibrated local transformation")
            current=current.getparent()
        if current is None:
            raise ValueError("ticks and observations must share the declared coordinate space")
    refs.sort()
    if len({v for v,_,_ in refs})!=len(refs):
        raise ValueError("repeated numerical ticks")
    first,y0,_=refs[0];last,y1,_=refs[-1]
    if y0==y1:
        raise ValueError("degenerate axis")
    def pixel(v):
        if not first<=v<=last:
            raise ValueError("source value outside calibrated axis range")
        return y0+(v-first)*(y1-y0)/(last-first)
    tick_gap=min(abs(b[1]-a[1]) for a,b in zip(refs,refs[1:]))
    for v,y,ly in refs:
        if not close(pixel(v),y) or abs(ly-y)>=tick_gap/2:
            raise ValueError("tick locations or label positions disagree with a common linear scale")
    if set(op["key_labels"])!=set(op["where"]):
        raise ValueError("bind every source record key to the observation")
    for col,label_id in op["key_labels"].items():
        label=lookup[label_id]
        if group not in label.iterancestors() or text(label)!=op["where"][col]:
            raise ValueError("source record identity differs from the original labelled group")
    old,before=read_record(root,op["before"],op)
    new,after=read_record(root,op["after"],op)
    old_y={k:pixel(v) for k,v in old.items()}
    new_y={k:pixel(v) for k,v in new.items()}
    x=coord(center,"cx")
    if not close(coord(center,"cy"),old_y["value"]) or not all(close(coord(stem,k),x) for k in ("x1","x2")):
        raise ValueError("old estimate or whisker position disagrees with source")
    for cap,k in ((low,"low"),(high,"high")):
        left,right=sorted([coord(cap,"x1"),coord(cap,"x2")])
        if not left<x<right or not all(close(coord(cap,y),old_y[k]) for y in ("y1","y2")):
            raise ValueError("old cap geometry disagrees with its source endpoint")
    # Preserve the SVG's original line endpoint order, including reversed axes.
    direction=next(((a,b) for a,b in (("high","low"),("low","high")) if
                    close(coord(stem,"y1"),old_y[a]) and close(coord(stem,"y2"),old_y[b])),None)
    if direction is None:
        raise ValueError("old whisker geometry disagrees with the original source interval")
    fmt=op["format"]; fields=[]
    for _,field,precision,conversion in Formatter().parse(fmt):
        if field is None:continue
        if field not in ("value","low","high","unit") or conversion or (precision and not re.fullmatch(r"\.(?:[0-9]|1[0-2])f",precision)) or (field=="unit" and precision):
            raise ValueError("use value, low, high, unit and optional numeric precision in readout format")
        fields.append(field)
    if set(fields)!={"value","low","high","unit"}:
        raise ValueError("readout must identify estimate, both endpoints and unit")
    old_label=fmt.format(**old,unit=op["unit"]);new_label=fmt.format(**new,unit=op["unit"])
    if readout.text!=old_label:
        raise ValueError("old visible readout differs from its original data")
    follow=op.get("readout_position","follow")
    if follow not in ("fixed","follow"):
        raise ValueError("readout_position must be follow or fixed")
    if follow=="follow":
        readout.set("y",serialized(coord(readout,"y")+new_y["value"]-old_y["value"]))
    readout.text=new_label
    center.set("cy",serialized(new_y["value"]))
    for attr,k in zip(("y1","y2"),direction):
        stem.set(attr,serialized(new_y[k]))
    for cap,k in ((low,"low"),(high,"high")):
        for attr in ("y1","y2"):cap.set(attr,serialized(new_y[k]))
    return dict(before=before,after=after,ticks=[dict(value=str(v),y=str(y)) for v,y,_ in refs],
                marks=[obj.get("id") for obj in targets],readout_y=readout.get("y"),rendered_y={k:serialized(v) for k,v in new_y.items()},readout=new_label)
