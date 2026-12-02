"""Check that each assigned slide inherits a layout, master and theme from the actual template."""
import hashlib,json,sys
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

def signature(part):
    # XML namespace declaration order and serialization do not affect the signature.
    tree=etree.fromstring(part.blob)
    return hashlib.sha256(etree.tostring(tree,method="c14n",exclusive=True)).hexdigest()

def lineage(layout):
    master=layout.slide_master
    theme=master.part.part_related_by(RT.THEME)
    return dict(layout_name=layout.name,layout=signature(layout.part),master=signature(master.part),theme=signature(theme))
template,output,mapping,report=map(Path,sys.argv[1:])
original=Presentation(template);actual=Presentation(output)
layouts=[l for m in original.slide_masters for l in m.slide_layouts]
plan=json.loads(mapping.read_text())
if len(plan)!=len(actual.slides):raise ValueError("supply an intended layout for every output page")
issues=[];rows=[]
for i,(slide,row) in enumerate(zip(actual.slides,plan),1):
    master=row.get("master")
    if master is not None and (type(master)!=int or not 0<=master<len(original.slide_masters)):raise ValueError("invalid intended master index")
    candidates=layouts if master is None else original.slide_masters[master].slide_layouts
    target=[l for l in candidates if l.name==row["layout"]]
    if not target:raise ValueError("unknown layout in template")
    observed=lineage(slide.slide_layout);valid=any(lineage(l)==observed for l in target)
    ids={ph.placeholder_format.idx for ph in slide.placeholders}
    missing=set(row.get("required_placeholders",[]))-ids
    if not valid or missing:issues.append(i)
    rows.append(dict(page=i,expected=row["layout"],observed=observed,template_match=valid,missing_placeholders=sorted(missing)))
report.write_text(json.dumps(dict(pages=rows,review=issues),indent=2,ensure_ascii=False))
if issues:raise SystemExit("layout/master/theme lineage or required placeholders differ")
