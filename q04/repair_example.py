"""Synthetic editable drawing. Run in an empty directory to inspect every file."""
from pathlib import Path
import json,subprocess,sys
skill=Path(__file__).resolve().parent
def write(name,obj):Path(name).write_text(json.dumps(obj,indent=2))
def inputs():
    Path("original.svg").write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="720" height="300" viewBox="0 0 720 300">
<defs><marker id="arrow" orient="auto-start-reverse" markerWidth="8" markerHeight="8" refX="7" refY="4"><path d="M0 0L7 4L0 8Z" fill="#076958"/></marker></defs>
<g font-family="sans-serif" fill="#14334b">
<text x="32" y="38" font-size="21">Optical reading   /   channel assignment</text>
<g id="probe" transform="translate(32 98)"><rect width="166" height="78" rx="8" fill="#dae9f0"/><text x="22" y="45" font-size="19">Light meter</text><circle id="OUT" cx="166" cy="39" r="4"/></g>
<g id="display" transform="translate(473 74)"><g transform="scale(1.2)">
<rect width="168" height="116" rx="7" fill="#e1f1ed"/><text x="65" y="65" font-size="17">Display</text>
<circle id="A" cx="0" cy="30" r="4"/><text x="12" y="35">A</text>
<circle id="B" cx="0" cy="85" r="4"/><text x="12" y="90">B</text>
</g></g>
<g transform="translate(100 60) scale(0.5)"><path id="reading" d="M196 154H480V100H746" fill="none" stroke="#076958" stroke-width="6" style="marker-start:url(#arrow)"/></g>
<g id="legend"><path d="M34 258H92" stroke="#076958" stroke-width="3" marker-end="url(#arrow)"/><text x="106" y="264">Reported reading direction</text></g>
</g></svg>''')
    write("order.json",{"reading":{"from":"OUT","to":"B","direction":"reported","note":"Reading goes from OUT to B. Channel A is not assigned."}})
    route={"id":"reading","from":{"id":"OUT"},"to":{"id":"B"},"via":[[340,137],[340,176]],"old":{"d":"M196 154H480V100H746"},"old_markers":["arrow",None,None],"arrow":"arrow","citation":{"file":"order.json","pointer":"/reading","quote":"Reading goes from OUT to B.","check_ports":True}}
    write("plan.json",{"protected":["probe","display","legend"],"routes":[route]})
if __name__=="__main__":
    if any(Path(".").iterdir()):raise SystemExit("use an empty working directory")
    inputs()
    subprocess.run([sys.executable,skill/"source_edit.py","original.svg","plan.json","final.svg"],check=True)
    subprocess.run([sys.executable,skill/"svg_proof.py","final.svg","proof","--before","original.svg","--protect","legend"],check=True)
    print("Synthetic original.svg, final.svg, final.edit-log.json and proof/ written")
