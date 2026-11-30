"""Check the case contract and re-open editable/preview deliverables on disk."""
import json,sys,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
case=json.loads(Path(sys.argv[1]).read_text())
root=Path(sys.argv[2])
r=json.loads((root/"result.json").read_text())
contract=case["output_contract"]
keys=contract if isinstance(contract,list) else contract.get("required",contract.keys())
if r.get("case_id")!=case["case_id"] or set(keys)-r.keys():raise ValueError("case_id or required fields mismatch")
# Check named artifacts from result.json too, so an unrelated valid preview cannot mask a stale path.
filenames=list(sys.argv[3:])
for field in ("editable_source","export_artifact"):
    value=r.get(field)
    names=value if isinstance(value,list) else [value]
    for name in names:
        if isinstance(name,dict):name=name.get("path")
        if isinstance(name,str) and Path(name).suffix.lower() in (".svg",".pptx",".png",".pdf",".tiff",".eps"):
            filenames.append(name)
for filename in dict.fromkeys(filenames):
    f=root/filename
    if not f.resolve().is_relative_to(root.resolve()):raise ValueError("artifact outside output directory: "+filename)
    if not f.is_file() or not f.stat().st_size:raise ValueError("missing artifact "+filename)
    if f.suffix.lower()==".svg":
        tree=ET.parse(f)
        if not any(tree.findall(".//{*}"+tag) for tag in ("text","path","rect","circle","ellipse","polygon","polyline","line","use")):raise ValueError("no editable geometry or text")
    if f.suffix.lower()==".pptx":
        with zipfile.ZipFile(f) as z:
            if z.testzip() or not any(n.startswith("ppt/slides/slide") and n.endswith(".xml") for n in z.namelist()):raise ValueError("invalid presentation")
    if f.suffix.lower()==".pdf" and not f.read_bytes().startswith(b"%PDF-"):raise ValueError("invalid PDF")
    if f.suffix.lower()==".png" and not f.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("invalid PNG")
print("Contract fields and listed artifact containers verified; inspect rendered content separately.")
