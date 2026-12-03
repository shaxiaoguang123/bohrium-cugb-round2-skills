"""Patch the given source SVG with scoped old-value, legend and numerical checks."""
import hashlib,json,math,re,sys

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
    # A shared symbol can appear in multiple panels. Redirect just this use.
    if field=="href":
        keys=[k for k in ("href","{http://www.w3.org/1999/xlink}href") if k in node.attrib]
        if E.QName(node).localname!="use" or len(keys)!=1 or node.get(keys[0])!=old:
            raise ValueError("expected one matching use reference")
        for ref in (old,new):
            if not ref.startswith("#") or ref[1:] not in lookup:
                raise ValueError("use must point at an existing local object")
        # Reject an indirect cycle through any nested instance.
        seen=set()
        pending=[lookup[new[1:]]]
        while pending:
            target=pending.pop()
            if target in seen:continue
            seen.add(target)
            for item in target.iter():
                if item is node:raise ValueError("cyclic use")
                if item.tag=="{http://www.w3.org/2000/svg}use":
                    ref=item.get("href",item.get("{http://www.w3.org/1999/xlink}href",""))
                    if not ref.startswith("#") or ref[1:] not in lookup:raise ValueError("unresolved nested use")
                    pending.append(lookup[ref[1:]])
        node.set(keys[0],new)
        return
    if field.startswith("inline."):
        # Preserve unrelated inline declarations. Refuse ambiguous or complex CSS.
        prop=field[7:]
        if prop not in {"marker-start","marker-end","fill","stroke","stroke-width","stroke-dasharray"}:
            raise ValueError("unsupported inline property")
        style=node.get("style","")
        if any(t in style for t in ("/*","!",chr(34),chr(39),chr(92))):raise ValueError("inspect complex CSS manually")
        parts=style.split(";")
        indices=[i for i,v in enumerate(parts) if v.partition(":")[0].strip().lower()==prop]
        if len(indices)!=1 or parts[indices[0]].partition(":")[2].strip()!=old:
            raise ValueError("ambiguous or stale inline property")
        if not new.strip() or any(c in new for c in ";{}!"):raise ValueError("expected a single property value")
        if prop.startswith("marker-") and new!="none":
            m=re.fullmatch(r"url\(#([^)]+)\)",new)
            if not m or m[1] not in lookup or E.QName(lookup[m[1]]).localname!="marker":
                raise ValueError("marker does not resolve")
        parts[indices[0]]=prop+":"+new
        node.set("style",";".join(parts))
        # Keep a matching fallback attribute consistent for other editors.
        if node.get(prop)==old:node.set(prop,new)
        return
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
protected={k:digest(lookup[k]) for k in spec.get("protected",[])};audit=[]
for op in spec["edits"]:
    node=lookup[op["id"]]
    if not op["source"].strip() or not op["reason"].strip():raise ValueError("missing source/reason")
    if "citation" in op:
        from evidence import evidence,matches
        ref=op["citation"]
        path=plan.parent/ref["file"]
        if not matches(ref["quote"],evidence(path,ref)):
            raise ValueError("excerpt absent at cited location for "+op["id"])
        op["source_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    if "bar" in op:
        # Linear vertical axis calibrated by two labelled ticks in this local coordinate system.
        if E.QName(node).localname!="rect":raise ValueError("bar needs rect")
        bar=op["bar"];(v0,y0),(v1,y1)=bar["ticks"];value=float(bar["value"]);base=float(bar["baseline"])
        if v0==v1 or y0==y1 or not all(map(math.isfinite,[v0,v1,y0,y1,value,base])):raise ValueError("invalid scale")
        pixel=lambda v:y0+(v-v0)*(y1-y0)/(v1-v0)
        top,bottom=sorted([pixel(value),pixel(base)])
        for field,v in [("y",top),("height",bottom-top)]:transform(node,field,op["old"][field],format(v,".10g"))
    else:transform(node,op["field"],op.get("old"),op["new"])
    audit.append(dict(op,after=digest(node)))
changed=[k for k,h in protected.items() if digest(lookup[k])!=h]
if changed:raise ValueError("protected group changed: "+str(changed))
doc.write(str(dst),encoding="UTF-8",xml_declaration=True)
dst.with_suffix(".edit-log.json").write_text(json.dumps(dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),edits=audit,protected=protected),ensure_ascii=False,indent=2))
