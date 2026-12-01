"""Draw and audit typed connections at named component ports."""
import json,sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,FancyArrowPatch
s=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2])
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
fig,ax=plt.subplots(figsize=s.get("size",[9,5]),layout="constrained")
ax.set(xlim=(0,1),ylim=(0,1));ax.axis("off")
ports={};seen=set();check=[];links=[]
styles={"material":("#17786d","-"),"signal":("#684b86","--"),"energy":("#a65d21","-.")}
for c in s["components"]:
    if c["id"] in seen or not c["source"]:raise ValueError("duplicate or unsourced component")
    seen.add(c["id"]);x,y,w,h=c["box"]
    if w<=0 or h<=0 or min(x,y)<0 or max(x+w,y+h)>1:raise ValueError("invalid component box")
    box=Rectangle((x,y),w,h,facecolor="#edf3f5",edgecolor="#365668")
    box.set_gid(c["id"]);ax.add_patch(box);ax.text(x+w/2,y+h/2,c["label"],ha="center",va="center")
    for p in c["ports"]:
        k=c["id"]+"."+p["id"];t=p["offset"]
        if k in ports or not 0<=t<=1 or p["kind"] not in styles or p["direction"] not in ("in","out","both"):raise ValueError("bad port "+k)
        point={"L":(x,y+t*h),"R":(x+w,y+t*h),"T":(x+t*w,y+h),"B":(x+t*w,y)}[p["side"]]
        ports[k]=(point,p);ax.plot(*point,marker="o",color="#29424e",ms=3)
        ax.annotate(p["id"],point,xytext=(2,4),textcoords="offset points",fontsize=7)
def crosses_interior(u,v,box):
    x,y,w,h=box;low,high=0.0,1.0
    for start,end,minimum,maximum in zip(u,v,(x+1e-7,y+1e-7),(x+w-1e-7,y+h-1e-7)):
        direction=end-start
        if abs(direction)<1e-12:
            if start<minimum or start>maximum:return False
            continue
        t1,t2=sorted(((minimum-start)/direction,(maximum-start)/direction))
        low=max(low,t1);high=min(high,t2)
        if low>=high:return False
    return True
connected=set()
for e in s["connections"]:
    if not e["source"] or e["id"] in seen:raise ValueError("unsourced or duplicate connection")
    seen.add(e["id"])
    a,pa=ports[e["from"]];b,pb=ports[e["to"]]
    if pa["direction"]=="in" or pb["direction"]=="out" or pa["kind"]!=pb["kind"]:raise ValueError("incompatible port directions/types: "+e["id"])
    color,ls=styles[pa["kind"]];pts=[a,*e.get("via",[]),b]
    for i,(u,v) in enumerate(zip(pts,pts[1:])):
        if tuple(u)==tuple(v):raise ValueError("zero-length route segment")
        if not all(0<=value<=1 for point in (u,v) for value in point):raise ValueError("route outside canvas")
        for component in s["components"]:
            if crosses_interior(u,v,component["box"]):
                check.append(f"{e['id']} segment {i+1} crosses {component['id']} interior; check port and reroute")
        ar=FancyArrowPatch(u,v,arrowstyle="-|>" if i==len(pts)-2 else "-",mutation_scale=12,color=color,linestyle=ls,linewidth=1.5)
        ar.set_gid(e["id"]+"-seg"+str(i));ax.add_patch(ar)
    connected.update((e["from"],e["to"]));links.append(dict(e,kind=pa["kind"],polyline=pts))
for k,(_,p) in ports.items():
    if k not in connected and not p.get("open_reason"):check.append(k+": unconnected; verify source")
for kind in dict.fromkeys(e["kind"] for e in links):
    color,ls=styles[kind];ax.plot([],[],color=color,linestyle=ls,label=kind)
if links:ax.legend(loc="upper center",bbox_to_anchor=(.5,0),ncol=3)
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("figure."+ext),dpi=220)
(out/"ports-map.json").write_text(json.dumps(dict(components=s["components"],connections=links,review=check),ensure_ascii=False,indent=2))
