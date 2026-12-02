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
# For mixed keys patch named glyph/text pairs in place. Flat, standalone
# heading-only keys can receive new rows without discarding their heading.
rows=plan["legend"].get("rows")
heading_only=(len(legend)==1 and legend[0].tag==SVG+"text" and not len(legend[0]))
offset_y=0.0
if rows is None:
    if not len(legend):
        pass
    elif heading_only:
        heading_y=float(legend[0].get("y","0"))
        offset_y=heading_y+float(plan["legend"].get("row_height",17))
    else:
        # Support simple pre-existing modulation-only keys in paired line/text order.
        children=list(legend)
        previous={e["expected_marker"] for e in entries if e.get("expected_marker") not in (None,"none")}
        known_captions={v.strip().casefold() for v in [*shapes,*labels.values(),*plan["legend"].get("old_labels",[])]}
        simple=(len(children)==2*len(used) and all(
            glyph.tag==SVG+"line" and text.tag==SVG+"text" and not len(glyph) and not len(text)
            and (text.text or "").strip().casefold() in known_captions
            and glyph.get("marker-end") in previous and not glyph.get("style")
            and not glyph.get("id") and not text.get("id")
            for glyph,text in zip(children[::2],children[1::2])))
        if not simple:raise ValueError("mixed or ambiguous legend: explicitly map legend.rows glyph/text IDs")
        for child in children:legend.remove(child)
elif not isinstance(rows,dict) or set(rows)!=set(used):
    raise ValueError("legend.rows must cover every changed modulation role")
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
edited_legend_ids=set()
for i,k in enumerate(used):
    if rows is not None:
        row=rows[k];glyph=elements[row["glyph_id"]];text=elements[row["text_id"]]
        if (glyph is text or legend not in glyph.iterancestors() or legend not in text.iterancestors()
                or glyph.tag not in [SVG+t for t in ("line","path","polyline")]
                or text.tag not in (SVG+"text",SVG+"tspan") or len(text)):
            raise ValueError("legend row must name its existing glyph and editable label inside the key")
        pair={row["glyph_id"],row["text_id"]}
        if pair & edited_legend_ids:raise ValueError("legend row mapped twice")
        edited_legend_ids.update(pair)
        endpoint=row.get("end","end")
        if endpoint not in ("start","end"):raise ValueError("invalid legend glyph endpoint")
        attribute="marker-"+endpoint
        style=dict(tuple(v.strip() for v in decl.split(":",1)) for decl in glyph.get("style","").split(";") if decl.strip())
        if text.text!=row["old_text"] or style.get(attribute,glyph.get(attribute))!=row["old_marker"]:
            raise ValueError("stale legend row for "+k)
        other="marker-"+("end" if endpoint=="start" else "start")
        if style.get(other,glyph.get(other,"none"))!="none":raise ValueError("ambiguous two-ended legend glyph")
        if attribute in style:
            style[attribute]=markers[k];glyph.set("style",";".join(f"{a}:{b}" for a,b in style.items()))
        glyph.set(attribute,markers[k]);text.text=labels[k]
    else:
        y=offset_y+8+i*float(plan["legend"].get("row_height",17))
        ET.SubElement(legend,SVG+"line",attrib={"x1":"0","x2":"28","y1":str(y),"y2":str(y),"stroke":"#232b31","marker-end":markers[k]})
        ET.SubElement(legend,SVG+"text",attrib={"x":"38","y":str(y+4),"font-size":str(plan["legend"].get("font_size",11))}).text=labels[k]
attached=set(root.iter())
if any(elements[k] not in attached or snapshot(elements[k])!=old for k,old in locks.items()):
    raise ValueError("protected content changed")
doc.write(str(target),encoding="UTF-8",xml_declaration=True)
target.with_suffix(".modulation.json").write_text(json.dumps(dict(changes=changes,old_legend=old_legend,
    new_legend=snapshot(legend),edited_legend_ids=sorted(edited_legend_ids),protected=locks,notation="SBGN Process Description modulation arc subset"),ensure_ascii=False,indent=2))
