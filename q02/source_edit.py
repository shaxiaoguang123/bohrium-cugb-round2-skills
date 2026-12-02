"""Patch the given source SVG with scoped old-value, legend and numerical checks."""
import hashlib,json,math,re,sys
from copy import deepcopy
from pathlib import Path
from lxml import etree as E
src,plan,dst=map(Path,sys.argv[1:]);spec=json.loads(plan.read_text())
if src.resolve()==dst.resolve():raise ValueError("preserve original")
doc=E.parse(str(src),E.XMLParser(resolve_entities=False,no_network=True,remove_blank_text=False))
lookup={}
for node in doc.xpath("//*[@id]"):
    key=node.get("id")
    if key in lookup:raise ValueError("duplicate id "+key)
    lookup[key]=node
def digest(el):return hashlib.sha256(E.tostring(el,method="c14n",with_comments=True)).hexdigest()
def transform(node,field,old,new):
    if field=="text":
        if len(node) or node.text!=old:raise ValueError("stale or mixed text; target the tspan")
        node.text=new
    else:
        if field not in {"fill","stroke","stroke-dasharray","stroke-width","marker-start","marker-end","d","points","transform","x","y","cx","cy","x1","y1","x2","y2","width","height","style"}:raise ValueError("unsupported attribute "+field)
        if node.get(field)!=old:raise ValueError("stale "+field)
        if field.startswith("marker-") and new!="none":
            match=re.fullmatch(r"url\(#([^)]+)\)",new)
            if not match or match[1] not in lookup or E.QName(lookup[match[1]]).localname!="marker":raise ValueError("marker does not resolve")
        node.set(field,new)
protected={k:digest(lookup[k]) for k in spec.get("protected",[])};audit=[];intervals=[]
for op in spec["edits"]:
    node=lookup[op["id"]]
    if not op["source"].strip() or not op["reason"].strip():raise ValueError("missing source/reason")
    interval_audit=None
    if "interval" in op:
        from interval_edit import apply_interval
        interval_audit=apply_interval(lookup,node,op["interval"],plan.resolve().parent)
    elif "bar" in op:
        # Linear vertical axis calibrated by two labelled ticks in this local coordinate system.
        if E.QName(node).localname!="rect":raise ValueError("bar needs rect")
        bar=op["bar"];(v0,y0),(v1,y1)=bar["ticks"];value=float(bar["value"]);base=float(bar["baseline"])
        if v0==v1 or y0==y1 or not all(map(math.isfinite,[v0,v1,y0,y1,value,base])):raise ValueError("invalid scale")
        pixel=lambda v:y0+(v-v0)*(y1-y0)/(v1-v0)
        top,bottom=sorted([pixel(value),pixel(base)])
        for field,v in [("y",top),("height",bottom-top)]:transform(node,field,op["old"][field],format(v,".10g"))
    else:transform(node,op["field"],op.get("old"),op["new"])
    item=dict(op,after=digest(node))
    if interval_audit is not None:
        item["interval_audit"]=interval_audit
        intervals.append((op,interval_audit))
    audit.append(item)
changed=[k for k,h in protected.items() if digest(lookup[k])!=h]
if changed:raise ValueError("protected group changed: "+str(changed))
if intervals:
    snapshot=deepcopy(doc)
    final={e.get("id"):e for e in snapshot.xpath("//*[@id]")}
    for op,record in intervals:
        checked=dict(op["interval"])
        checked["before"]=checked["after"]
        current=apply_interval(final,final[op["id"]],checked,plan.resolve().parent)
        if current["before"]["sha256"]!=record["after"]["sha256"] or current["readout_y"]!=record["readout_y"]:
            raise ValueError("source or attached readout changed after interval correction")
doc.write(str(dst),encoding="UTF-8",xml_declaration=True)
dst.with_suffix(".edit-log.json").write_text(json.dumps(dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),edits=audit,protected=protected),ensure_ascii=False,indent=2))
