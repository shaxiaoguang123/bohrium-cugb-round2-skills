"""Compose a source-linked containment tree with individually editable text lines.

Supply the desired installed font family in "font", and explicit newlines in labels.
Measured ink, baselines, and PDF glyph-check status are recorded in hierarchy-map.json.
"""
import json
import subprocess
import sys
from pathlib import Path
from lxml import etree as E
from label_metrics import measure_labels, XML_SPACE

cfg,out=map(Path,sys.argv[1:]);spec=json.loads(cfg.read_text())
family=spec.get("font","DejaVu Sans");size=15
def labels(node):
    yield node["label"].strip()
    for child in node.get("members",[]):
        yield from labels(child)

ink,proof=measure_labels(labels(spec["root"]),family,size)
# Keep the existing nominal spacing unless real glyph extents need more room.
ascent=max(size, max(-box[1] for box in ink.values()))
descent=max(box[3] for box in ink.values())
line_step=max(21,ascent+descent+3)
ns="http://www.w3.org/2000/svg"
def el(parent,tag,attrs,text=None):
    n=E.SubElement(parent,"{"+ns+"}"+tag,{k:str(v) for k,v in attrs.items()})
    if text is not None:n.text=str(text)
    return n

seen=set();layout={};padding=16;gap=12
def measure(item,parent=None):
    key=item["id"];label=item["label"].strip()
    if not key or any(c.isspace() for c in key) or key in seen or not label or not item["source"].strip():
        raise ValueError("object needs unique nonblank ID, label and source")
    seen.add(key)
    if parent is not None and not item.get("membership_source","").strip():
        raise ValueError("membership needs its own supporting locator: "+key)
    lines=label.splitlines()
    boxes=[ink[t] for t in lines if t.strip()]
    left_overhang=max(0,-min(b[0] for b in boxes))
    tx=padding+left_overhang
    tw=tx+max(b[2] for b in boxes)+padding
    header=padding+line_step*len(lines)
    members=item.get("members",[])
    placements=[]
    if not members:
        w=max(tw,108);h=header+padding
    else:
        cols=item.get("columns",min(2,len(members)))
        if type(cols)!=int or not 1<=cols<=len(members):raise ValueError("columns must fit the member list")
        dims=[measure(child,key) for child in members]
        widths=[max(w for w,h in dims[c::cols]) for c in range(cols)]
        heights=[max(h for w,h in dims[r:r+cols]) for r in range(0,len(dims),cols)]
        for i,child in enumerate(members):
            c=i%cols;r=i//cols
            placements.append((child,padding+sum(widths[:c])+gap*c,header+gap+sum(heights[:r])+gap*r))
        w=max(tw,2*padding+sum(widths)+gap*(cols-1))
        h=header+gap+sum(heights)+gap*(len(heights)-1)+padding
    layout[key]=(lines,w,h,placements,tx)
    return w,h

tree=spec["root"];width,height=measure(tree)
svg=E.Element("{"+ns+"}svg",nsmap={None:ns},attrib={"width":str(width+24),"height":str(height+24),"viewBox":f"0 0 {width+24} {height+24}","font-family":family})
el(svg,"title",{},spec.get("title",tree["label"]))
el(svg,"desc",{},"Enclosure represents only the stated source-backed membership. Distances and areas do not encode measurements.")
ledger={}
def draw(parent,item,x,y,ax,ay,depth,parent_id=None):
    key=item["id"];lines,w,h,placements,tx=layout[key]
    group=el(parent,"g",{"id":key,"transform":f"translate({x} {y})"})
    el(group,"title",{},item["label"]);el(group,"desc",{},item["source"])
    colour=item.get("fill",("#eff5f7" if depth%2==0 else "#e5efec") if placements else "#ffffff")
    el(group,"rect",{"width":w,"height":h,"rx":8,"stroke":"#476774","fill":colour})
    txt=el(group,"text",{"x":tx,"y":padding+ascent,"font-size":size,"fill":"#203d4b",XML_SPACE:"preserve"})
    for i,line in enumerate(lines):
        el(txt,"tspan",{"x":tx,"y":padding+ascent+i*line_step},line)
    ledger[key]=dict(parent=parent_id,label=item["label"],source=item["source"],membership_source=item.get("membership_source"),box_viewbox=[ax,ay,w,h],
                     text_lines=[dict(text=line,baseline=ay+padding+ascent+i*line_step) for i,line in enumerate(lines)])
    for child,cx,cy in placements:
        draw(group,child,cx,cy,ax+cx,ay+cy,depth+1,key)
draw(svg,tree,12,12,12,12,0)
out.mkdir(parents=True,exist_ok=True)
final=out/"hierarchy.svg";E.ElementTree(svg).write(str(final),encoding="UTF-8",xml_declaration=True)
(out/"hierarchy-map.json").write_text(json.dumps(dict(figure=spec.get("title",tree["label"]),objects=ledger,label_measurement=proof),ensure_ascii=False,indent=2))
subprocess.run([sys.executable,Path(__file__).with_name("svg_proof.py"),final,out,"--dpi",str(spec.get("dpi",180))],check=True)
