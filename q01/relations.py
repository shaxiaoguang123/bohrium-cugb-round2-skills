"""Resolve schematic objects, check required relations and bind provenance to actual IDs."""
import json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
src,ledger,out=map(Path,sys.argv[1:])
root=ET.parse(src);nodes={}
for el in root.iter():
    i=el.get("id")
    if i:
        if i in nodes:raise ValueError("duplicate SVG id: "+i)
        nodes[i]=el
spec=json.loads(ledger.read_text());issues=[];audit=[]
for item in spec["objects"]:
    i=item["id"];el=nodes.get(i)
    if el is None:issues.append([i,"object absent"]);continue
    label=nodes.get(item.get("label_id",i+"-label"))
    target=label if label is not None else el
    text=" ".join(t.strip() for t in target.itertext() if t.strip())
    if not item["source"] or (item.get("label") and item["label"] not in text):issues.append([i,"check source or grouped label"])
    audit.append(dict(item,svg_tag=el.tag.split("}")[-1],observed=text))
ids={e["id"] for e in spec["objects"]}
for e in spec["edges"]:
    el=nodes.get(e["id"]);u=e["from"];v=e["to"]
    if u not in ids or v not in ids or not e["source"] or el is None:issues.append([e["id"],"missing endpoint, edge or evidence"]);continue
    attrs=[(n.get("marker-start"),n.get("marker-end"),n.get("style","")) for n in el.iter()]
    markers=[part for triple in attrs for part in triple if part and "url(" in part]
    audit.append(dict(e,observed_markers=markers,check_visually="confirm arrow endpoint, direction and legend against source"))
out.write_text(json.dumps(dict(elements=audit,issues=issues),ensure_ascii=False,indent=2))
if issues:raise SystemExit("schematic has unresolved objects/relations")
