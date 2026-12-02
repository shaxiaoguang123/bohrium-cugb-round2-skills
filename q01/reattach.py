"""Bind edited objects to their original connectors and captions in viewport coordinates."""
import base64
import math
import re
import shutil
from pathlib import Path
from lxml import etree as ET
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from playwright.sync_api import sync_playwright

GEOMETRY=r"""plan=>{
 const root=document.documentElement,inv=root.getScreenCTM().inverse();
 function find(id){const found=document.querySelectorAll('#'+CSS.escape(id));if(found.length!==1)throw Error('missing/ambiguous '+id);return found[0]}
 function toRoot(el,p){return p.matrixTransform(el.getScreenCTM()).matrixTransform(inv)}
 function pair(p){if(!Number.isFinite(p.x+p.y))throw Error('bad transform');return [p.x,p.y]}
 function anchor(port){let n=find(port.id),b=n.getBBox(),[x,y]=port.anchor;
    if(!b.width||!b.height||![x,y].every(v=>typeof v==='number' && v>=0 && v<=1))throw Error('bad port '+port.id);
    return toRoot(n,new DOMPoint(b.x+b.width*x,b.y+b.height*y));}
 const edges={};
 for(const e of plan.edges||[]){
    const n=find(e.id),length=n.getTotalLength(),css=getComputedStyle(n);
    if(!(length>0))throw Error('empty connector');
    const refs=[css.markerStart,css.markerEnd];const flags=refs.map(v=>v!=='none');
    if(flags[0]===flags[1])throw Error('expected exactly one directed marker: '+e.id);
    const uri=refs[flags[0]?0:1].match(/url\(["']?(.*?)["']?\)$/);
    const resolved=uri && new URL(uri[1],document.baseURI);
    if (!resolved || resolved.href.split('#')[0]!==document.baseURI.split('#')[0])throw Error('external marker dependency: '+e.id);
    const marker=decodeURIComponent(resolved.hash.slice(1));
    if(marker!==e.marker||find(marker).localName!=='marker')throw Error('marker and legend differ: '+e.id);
    const logical=[anchor(e.from),anchor(e.to)];const original=[n.getPointAtLength(0),n.getPointAtLength(length)];
    let ordered=flags[0]?[logical[1],logical[0]]:logical;
    const local=root.getScreenCTM(),into=n.getScreenCTM().inverse();
    edges[e.id]={root_ends:original.map(p=>pair(toRoot(n,p))),root_targets:ordered.map(pair),
       local_ends:original.map(pair),local_targets:ordered.map(p=>pair(p.matrixTransform(local).matrixTransform(into))),
       marker,marker_at:flags[0]?'start':'end'};
 }
 const labels={};
 for(const l of plan.labels||[]){
    const n=find(l.id),b=n.getBBox();if(!b.width || !b.height || n.textContent.trim()!==l.expected_text)throw Error('stale or empty label: '+l.id);
    if(getComputedStyle(n).transform!=='none' && !n.hasAttribute('transform'))throw Error('CSS transform requires manual label edit');
    const center=toRoot(n,new DOMPoint(b.x+b.width/2,b.y+b.height/2)),parent=n.parentElement;
    const m=parent.getScreenCTM().inverse().multiply(root.getScreenCTM());
    labels[l.id]={center:pair(center),anchor:pair(anchor(l.port)),to_parent:[m.a,m.b,m.c,m.d]};
 }
 return {edges,labels}
}"""

def pointstr(pt):return " ".join(format(x,".12g") for x in pt)

def polyline_points(points,wanted):
    pts=[list(p) for p in points]
    updates={}
    if len(pts)>2:
        for end,near,side in ((0,1,0),(len(pts)-1,len(pts)-2,1)):
            for axis in (0,1):
                if abs(pts[end][axis]-pts[near][axis])>1e-7:continue
                key=near,axis
                if key in updates and abs(updates[key]-wanted[side][axis])>1e-6:
                    raise ValueError("incompatible shared elbow; specify a source-approved route")
                updates[key]=wanted[side][axis]
    for (idx,axis),value in updates.items():pts[idx][axis]=value
    pts[0],pts[-1]=wanted
    return pts

def adjust_endpoint_path(node, original, wanted):
    tag=ET.QName(node).localname
    delta=[[target[j]-old[j] for j in (0,1)] for old,target in zip(original,wanted)]
    def shifted(point,d):return tuple(a+b for a,b in zip(point,d))
    if tag=="line":
        for endpoint,axes in zip(wanted,(("x1","y1"),("x2","y2"))):
            for k,v in zip(axes,endpoint):node.set(k,format(v,".12g"))
        return
    if tag=="polyline":
        nums=list(map(float,re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][+-]?\d+)?",node.get("points",""))))
        if len(nums)<4 or len(nums)%2:raise ValueError("invalid polyline")
        pts=polyline_points(list(zip(nums[::2],nums[1::2])),wanted)
        node.set("points"," ".join(pointstr(p) for p in pts));return
    if tag!="path":raise ValueError("unsupported connector "+tag)
    d=node.get("d","")
    if re.search("[aAzZ]",d):raise ValueError("closed or elliptical path needs an explicit path edit")
    pen=RecordingPen();parse_path(d,pen)
    ops=[(op,list(args)) for op,args in pen.value if op!="endPath"]
    if len(ops)<2 or ops[0][0]!="moveTo" or any(op not in ("lineTo","curveTo","qCurveTo") for op,_ in ops[1:]):
        raise ValueError("require a single open line/quadratic/cubic subpath")
    if all(op=="lineTo" for op,_ in ops[1:]):
        pts=polyline_points([pts[0] for _,pts in ops],wanted)
        node.set("d","M "+pointstr(pts[0])+" "+" ".join("L "+pointstr(pt) for pt in pts[1:]));return
    ops[0][1][0]=wanted[0];ops[-1][1][-1]=wanted[1]
    if len(ops)==2 and ops[1][0]=="qCurveTo":
        ops[1][1][0]=shifted(ops[1][1][0],[(a+b)/2 for a,b in zip(*delta)])
    else:
        if ops[1][0] in ("curveTo","qCurveTo"):ops[1][1][0]=shifted(ops[1][1][0],delta[0])
        if ops[-1][0] in ("curveTo","qCurveTo"):ops[-1][1][-2]=shifted(ops[-1][1][-2],delta[1])
    letters={"moveTo":"M","lineTo":"L","curveTo":"C","qCurveTo":"Q"}
    node.set("d"," ".join(letters[op]+" "+" ".join(pointstr(p) for p in args) for op,args in ops))

def repair(src,doc,lookup,plan):
    edges=plan.get("edges",[]);labels=plan.get("labels",[])
    if not edges and not labels:raise ValueError("empty attachments")
    ids=[entry["id"] for entry in [*edges,*labels]]
    if len(ids)!=len(set(ids)) or any(not e.get("source","").strip() for e in [*edges,*labels]):
        raise ValueError("duplicate attachment or missing source")
    for edge in edges:
        max_gap=edge["tolerance"]
        if type(max_gap) not in (float,int) or not math.isfinite(max_gap) or max_gap<0:raise ValueError("tolerance must be finite and nonnegative")
    with sync_playwright() as pw:
        opts={}
        if not Path(pw.chromium.executable_path).exists():
            system=next((v for cmd in ("chromium","chromium-browser","google-chrome") if (v:=shutil.which(cmd))),None)
            opts={"executable_path":system} if system else {"channel":"chrome"}
        browser=pw.chromium.launch(headless=True,**opts);page=browser.new_page(java_script_enabled=False)
        page.route("**/*",lambda route:route.abort())
        def inspect(data):
            page.goto("data:image/svg+xml;base64,"+base64.b64encode(data).decode())
            return page.evaluate(GEOMETRY,plan)
        before=inspect(src.read_bytes());after=inspect(ET.tostring(doc,encoding="utf-8"))
        rows=[]
        for e in edges:
            key=e["id"];old,new=before["edges"][key],after["edges"][key]
            if old["marker_at"]!=new["marker_at"] or max(math.dist(a,b) for a,b in zip(old["root_ends"],old["root_targets"]))>e["tolerance"]:
                raise ValueError("original port/marker topology does not match: "+key)
            if max(math.dist(a,b) for a,b in zip(new["local_ends"],new["local_targets"]))>1e-6:
                adjust_endpoint_path(lookup[key],new["local_ends"],new["local_targets"])
            rows.append(dict(e,kind="connector",before=old["root_ends"],target=new["root_targets"],marker_at=new["marker_at"]))
        for l in labels:
            key=l["id"];old,new=before["labels"][key],after["labels"][key];node=lookup[key]
            desired=[new["anchor"][i]+old["center"][i]-old["anchor"][i] for i in (0,1)]
            x,y=[a-b for a,b in zip(desired,new["center"])];a,b,c,d=new["to_parent"]
            local=(a*x+c*y,b*x+d*y)
            if math.hypot(*local)>1e-7:node.set("transform",("translate("+pointstr(local)+") "+node.get("transform","")).strip())
            rows.append(dict(l,kind="caption",before=old["center"],target=desired))
        final=inspect(ET.tostring(doc,encoding="utf-8"));browser.close()
        for row in rows:
            k=row["id"]
            if row["kind"]=="connector":
                row["after"]=final["edges"][k]["root_ends"]
                row["max_gap"]=max(math.dist(p,q) for p,q in zip(row["after"],final["edges"][k]["root_targets"]))
                if row["max_gap"]>max(1e-3,row["tolerance"]):raise ValueError("final connector is detached: "+k)
            else:
                row["after"]=final["labels"][k]["center"]
                if math.dist(row["after"],row["target"])>.02:raise ValueError("final label is displaced: "+k)
        return rows
