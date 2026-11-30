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
for filename in sys.argv[3:]:
    f=root/filename
    if not f.is_file() or not f.stat().st_size:raise ValueError("missing artifact "+filename)
    if f.suffix.lower()==".svg":
        tree=ET.parse(f)
        if not tree.findall(".//{*}text") and not tree.findall(".//{*}path"):raise ValueError("no editable geometry or text")
    if f.suffix.lower()==".pptx":
        with zipfile.ZipFile(f) as z:
            if z.testzip() or not any(n.startswith("ppt/slides/slide") and n.endswith(".xml") for n in z.namelist()):raise ValueError("invalid presentation")
    if f.suffix.lower()==".pdf" and not f.read_bytes().startswith(b"%PDF-"):raise ValueError("invalid PDF")
    if f.suffix.lower()==".png" and not f.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("invalid PNG")
print("Contract fields and listed artifact containers verified; inspect rendered content separately.")
