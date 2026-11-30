"""Apply scoped textual or styling edits by existing SVG ID with old-value guards."""
import json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
src,plan,out=map(Path,sys.argv[1:])
if src.resolve()==out.resolve():raise ValueError("keep source intact")
ET.register_namespace("","http://www.w3.org/2000/svg")
tree=ET.parse(src)
for e in json.loads(plan.read_text()):
    hits=[n for n in tree.iter() if n.get("id")==e["id"]]
    if len(hits)!=1:raise ValueError("ambiguous or missing id "+e["id"])
    n=hits[0];k=e["field"]
    if k=="text":
        if list(n) or n.text!=e["old"]:raise ValueError("stale text or mixed content; select individual tspan")
        n.text=e["new"]
    else:
        if k not in {"x","y","transform","fill","stroke","stroke-width","d","style","width","height"} or n.get(k)!=e["old"]:raise ValueError("invalid or stale attribute")
        n.set(k,e["new"])
tree.write(out,encoding="utf-8",xml_declaration=True)
