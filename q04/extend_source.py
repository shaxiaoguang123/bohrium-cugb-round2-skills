"""Extend the supplied SVG by reusing its component symbols and arrowheads."""
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from lxml import etree as E

SVG = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}"
source, order, output = map(Path, sys.argv[1:])
if source.resolve() == output.resolve():
    raise ValueError("write a new drawing")
request = json.loads(order.read_text())
tree = E.parse(str(source), E.XMLParser(resolve_entities=False, no_network=True))
by_id = {}
for node in tree.xpath("//*[@id]"):
    key = node.get("id")
    if key in by_id:
        raise ValueError("source has duplicate id: " + key)
    by_id[key] = node
layer = by_id[request["layer"]]
if layer.tag != SVG+"g" or any(a.tag in (SVG+"defs", SVG+"symbol") for a in layer.iterancestors()):
    raise ValueError("select a rendered component group")
expected = request["counts"]
if not expected or any(k not in by_id or by_id[k].tag != SVG+"symbol" for k in expected):
    raise ValueError("select actual symbol definitions from the source drawing")
counts = Counter()
for use in layer.iter(SVG+"use"):
    if not any(a.tag in (SVG+"defs", SVG+"symbol") for a in use.iterancestors()):
        href=use.get("href") or use.get(XLINK+"href","")
        if href.startswith("#"):counts[href[1:]]+=1
for key, target in expected.items():
    if counts[key] != target["before"]:
        raise ValueError("stale source count for " + key)
    if type(target["after"]) is not int or target["after"] < target["before"]:
        raise ValueError("this operation adds instances; use the source editor for removal")

def new_id(key):
    if not key or key in by_id:raise ValueError("missing or occupied id: "+str(key))

def finite(values):
    if not all(type(v) in (int,float) and math.isfinite(v) for v in values):raise ValueError("invalid local coordinates")
    return [str(v) for v in values]

def to_layer(point,node):
    """Map a point through a chain of SVG transforms into the connection-layer coordinates."""
    x,y=point
    number=r"[+-]?(?:[0-9]*[.][0-9]+|[0-9]+[.]?)(?:[eE][+-]?[0-9]+)?"
    while node is not layer:
        if node.tag==SVG+"svg" or re.search(r"(?:^|;)\s*transform\s*:",node.get("style",""),re.I):
            raise ValueError("nested viewport or CSS transform; provide verified layer-space port")
        raw=node.get("transform","")
        rest=re.sub(r"[a-zA-Z]+\s*\([^()]*\)","",raw)
        if rest.strip(" ,\t\r\n"):raise ValueError("unsupported transform; provide verified layer-space port")
        for name,args in reversed(re.findall(r"([a-zA-Z]+)\s*\(([^()]*)\)",raw)):
            if re.sub(number,"",args).strip(" ,\t\r\n"):raise ValueError("unsupported transform; provide verified layer-space port")
            v=list(map(float,re.findall(number,args)))
            if name=="matrix" and len(v)==6:
                a,b,c,d,e,f=v;x,y=a*x+c*y+e,b*x+d*y+f
            elif name=="translate" and len(v) in (1,2):x+=v[0];y+=v[1] if len(v)==2 else 0
            elif name=="scale" and len(v) in (1,2):x*=v[0];y*=v[-1]
            elif name=="rotate" and len(v) in (1,3):
                cx,cy=v[1:] if len(v)==3 else (0,0);r=math.radians(v[0]);x,y=x-cx,y-cy
                x,y=cx+math.cos(r)*x-math.sin(r)*y,cy+math.sin(r)*x+math.cos(r)*y
            elif name=="skewX" and len(v)==1:x+=math.tan(math.radians(v[0]))*y
            elif name=="skewY" and len(v)==1:y+=math.tan(math.radians(v[0]))*x
            else:raise ValueError("unsupported transform; provide verified layer-space port")
        node=node.getparent()
    return x,y

def distance(point,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=min(1,max(0,((point[0]-a[0])*dx+(point[1]-a[1])*dy)/(dx*dx+dy*dy))) if dx or dy else 0
    return math.hypot(point[0]-a[0]-t*dx,point[1]-a[1]-t*dy)

def check_endpoint(edge,side,point):
    node=by_id.get(edge[side])
    if node is None or layer not in node.iterancestors() or node.tag not in (SVG+"g",SVG+"use"):
        raise ValueError("endpoint must be an actual instance in the component layer")
    uses=[u for u in node.iter(SVG+"use") if not any(a.tag in (SVG+"defs",SVG+"symbol") for a in u.iterancestors())]
    if not uses:raise ValueError("endpoint does not contain a rendered symbol instance")
    explicit=edge.get(side+"_port")
    if explicit is not None:
        xy=explicit["at"];finite(xy)
        if len(xy)!=2 or not isinstance(explicit.get("source"),str) or not explicit["source"].strip() or math.dist(xy,point)>1e-5:
            raise ValueError("route misses declared source-backed layer-space port: "+side)
        return
    if len(uses)!=1:raise ValueError("assembly needs an explicit verified port")
    use=uses[0]
    try:
        x,y,w,h=(float(use.get(k,"0").removesuffix("px")) for k in ("x","y","width","height"))
    except ValueError as error:raise ValueError("non-numeric viewport requires an explicit verified port") from error
    if min(w,h)<=0:raise ValueError("missing viewport; provide an explicit verified port")
    corners=[to_layer(pt,use) for pt in [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]]
    segments=list(zip(corners,corners[1:]+corners[:1]))
    tolerance=max(1e-6,min(math.dist(a,b) for a,b in segments)*.015)
    if min(distance(point,a,b) for a,b in segments)>tolerance:
        raise ValueError("route misses its component boundary or explicit port: "+side)

changes=[]
for part in request["add"]:
    key,symbol,tag=part["id"],part["symbol"],part["tag"]
    new_id(key)
    if symbol not in expected or not tag.strip() or not part["source"].strip():raise ValueError("missing symbol, designation or source")
    x,y,w,h=finite(part["box"])
    if float(w)<=0 or float(h)<=0:raise ValueError("nonpositive symbol viewport")
    group=E.SubElement(layer,SVG+"g",id=key)
    E.SubElement(group,SVG+"title").text=tag
    E.SubElement(group,SVG+"desc").text=part["source"]
    E.SubElement(group,SVG+"use",{"href":"#"+symbol,XLINK+"href":"#"+symbol,"x":x,"y":y,"width":w,"height":h})
    tx,ty=finite(part["tag_at"])
    E.SubElement(group,SVG+"text",x=tx,y=ty).text=tag
    by_id[key]=group;counts[symbol]+=1;changes.append(dict(part,operation="insert-symbol"))
for edge in request.get("links",[]):
    key=edge["id"];new_id(key)
    points=edge["points"]
    if len(points)<2 or any(len(p)!=2 for p in points) or any(a==b for a,b in zip(points,points[1:])):raise ValueError("invalid route")
    for pt in points:finite(pt)
    check_endpoint(edge,"from",points[0]);check_endpoint(edge,"to",points[-1])
    marker=by_id.get(edge["marker"])
    if marker is None or marker.tag!=SVG+"marker" or not edge["source"].strip():raise ValueError("missing source flow marker or evidence")
    attrs={"id":key,"points":" ".join(",".join(finite(p)) for p in points),"fill":"none","marker-end":"url(#"+edge["marker"]+")"}
    if edge.get("class"):attrs["class"]=edge["class"]
    if edge.get("stroke"):attrs["stroke"]=edge["stroke"]
    if "stroke" not in attrs and "class" not in attrs:raise ValueError("specify stroke or original line class")
    line=E.Element(SVG+"polyline",attrs);layer.insert(0,line);by_id[key]=line
    E.SubElement(line,SVG+"desc").text=edge["source"];changes.append(dict(edge,operation="insert-connection"))
if any(counts[k]!=v["after"] for k,v in expected.items()):raise ValueError("result does not match source-backed bill of materials")
tree.write(str(output),encoding="UTF-8",xml_declaration=True)
output.with_suffix(".bom.json").write_text(json.dumps({"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"layer":request["layer"],"counts":{k:counts[k] for k in expected},"changes":changes},ensure_ascii=False,indent=2))
