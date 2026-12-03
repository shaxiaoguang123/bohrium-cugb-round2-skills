"""Repair evidenced process-modulation endpoints and their legend in an existing SVG."""
import hashlib
import json
import sys
from pathlib import Path
from lxml import etree as ET

SVG = "{http://www.w3.org/2000/svg}"
source, specfile, target = map(Path, sys.argv[1:])
if source.resolve() == target.resolve():
    raise ValueError("preserve the original SVG")
doc = ET.parse(str(source), ET.XMLParser(resolve_entities=False, no_network=True))
root = doc.getroot()
if root.tag != SVG + "svg":
    raise ValueError("expected SVG")
plan = json.loads(specfile.read_text())
elements = {}
for node in root.iter():
    key = node.get("id")
    if key:
        if key in elements:
            raise ValueError("ambiguous original ID: " + key)
        elements[key] = node
def snapshot(node):
    return hashlib.sha256(ET.tostring(node,method="c14n")).hexdigest()

locks = {k:snapshot(elements[k]) for k in plan.get("protected", [])}
legend = elements[plan["legend"]["id"]]
if legend.tag != SVG+"g":
    raise ValueError("target an existing legend-only group")
old_legend = snapshot(legend)
if plan["legend"].get("expected_hash",old_legend) != old_legend:
    raise ValueError("stale legend")
entries = plan["arcs"]
if not entries or len(set(e["id"] for e in entries)) != len(entries):
    raise ValueError("provide one edit per modulated process arc")
shapes = {"stimulation":("path",{"d":"M1 1 L9 5 L1 9 Z","fill":"white"}),
          "inhibition":("path",{"d":"M9 0.5 V9.5","fill":"none"}),
          "catalysis":("circle",{"cx":"5","cy":"5","r":"4","fill":"white"})}
labels = plan["legend"]["labels"]
used = list(dict.fromkeys(e["role"] for e in entries))
if set(labels) != set(used) or any(k not in shapes for k in used):
    raise ValueError("legend labels must cover exactly the evidenced modulation types")
# Only this named group's children are replaced. Check it is not an ancestor of the edited content.
if any(elements[e[k]] in set(legend.iter()) for e in entries for k in ("id","entity_id","process_id")):
    raise ValueError("legend must not contain source entities or arcs")
for child in list(legend):
    legend.remove(child)
legend.text = None
defs = root.find(SVG+"defs")
if defs is None:
    defs = ET.Element(SVG+"defs"); root.insert(0,defs)
markers={}
for k in used:
    name="evidence-mod-"+k
    if name in elements:raise ValueError("reserved marker ID already exists: "+name)
    marker=ET.SubElement(defs,SVG+"marker",id=name,viewBox="0 0 10 10",refX="9",refY="5",
                         markerWidth="7",markerHeight="7",markerUnits="strokeWidth",orient="auto-start-reverse",
                         overflow="visible")
    tag,attributes=shapes[k]
    ET.SubElement(marker,SVG+tag,attrib={**attributes,"stroke":"#232b31","stroke-width":"1.4"})
    markers[k]=f"url(#{name})"

changes=[]
for e in entries:
    arm,entity,process=(elements[k] for k in (e["id"],e["entity_id"],e["process_id"]))
    if arm.tag not in [SVG+t for t in ("line","path","polyline")] or entity is process:
        raise ValueError("require independent entity and process objects plus a drawn arc")
    end=e["process_at"]
    if end not in ("start","end") or not all(e.get(k,"").strip() for k in ("source","quote","interpretation")):
        raise ValueError("supply physical process end, actual excerpt, source and interpretation")
    ref="marker-"+end; other="marker-"+("start" if end=="end" else "end")
    # Require directly declared marker state; do not silently override an inherited CSS convention.
    style={}
    for decl in arm.get("style","").split(";"):
        if decl.strip():
            attr,value=decl.split(":",1);style[attr.strip()]=value.strip()
    observed=style.get(ref,arm.get(ref))
    if "expected_marker" not in e or observed!=e["expected_marker"]:
        raise ValueError("stale endpoint for "+e["id"])
    opposite=style.get(other,arm.get(other,"none"))
    if opposite!="none":raise ValueError("other endpoint has a glyph; review source direction")
    style[ref]=markers[e["role"]];style[other]="none"
    arm.set("style",";".join(f"{k}:{v}" for k,v in style.items()))
    arm.set(ref,markers[e["role"]]);arm.set(other,"none")
    changes.append(dict(e,old_marker=observed,new_marker=markers[e["role"]]))
for i,k in enumerate(used):
    y=8+i*float(plan["legend"].get("row_height",17))
    ET.SubElement(legend,SVG+"line",attrib={"x1":"0","x2":"28","y1":str(y),"y2":str(y),"stroke":"#232b31","marker-end":markers[k]})
    ET.SubElement(legend,SVG+"text",attrib={"x":"38","y":str(y+4),"font-size":str(plan["legend"].get("font_size",11))}).text=labels[k]
attached=set(root.iter())
if any(elements[k] not in attached or snapshot(elements[k])!=old for k,old in locks.items()):
    raise ValueError("protected content changed")
doc.write(str(target),encoding="UTF-8",xml_declaration=True)
target.with_suffix(".modulation.json").write_text(json.dumps(dict(changes=changes,old_legend=old_legend,
    new_legend=snapshot(legend),protected=locks,notation="SBGN Process Description modulation arc subset"),ensure_ascii=False,indent=2))
