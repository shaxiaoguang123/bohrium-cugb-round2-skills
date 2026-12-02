"""Draw and audit typed connections at named component ports."""
import json,sys,math,textwrap
from itertools import combinations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,FancyArrowPatch
s=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2])
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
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

def shared_span(a,b,c,d):
    """Positive-length collinear intersection in diagram coordinates; touching is not a shared run."""
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    if length<=1e-10:return None
    dx/=length;dy/=length
    if max(abs(dx*(p[1]-a[1])-dy*(p[0]-a[0])) for p in (c,d))>1e-7:return None
    t=sorted(dx*(p[0]-a[0])+dy*(p[1]-a[1]) for p in (c,d))
    lo,hi=max(0,t[0]),min(length,t[1])
    if hi-lo<=1e-7:return None
    return [[round(a[0]+v*dx,8),round(a[1]+v*dy,8)] for v in (lo,hi)]

def render_panel(ax,mode):
    prefix=(mode["id"]+"--") if mode else ""
    if mode:
        states=mode["states"]
        if set(states)!={e["id"] for e in s["connections"]}:raise ValueError("every physical link must have an explicit active/inactive/unknown state in "+mode["id"])
        ax.set_title(textwrap.fill(mode["label"],42),loc="left",fontsize=13,color="#254f58",fontweight="bold")
    ax.set(xlim=(0,1),ylim=(0,1));ax.axis("off")
    ports={};seen=set();check=[];links=[]
    styles={"material":("#17786d","-"),"signal":("#684b86","--"),"energy":("#a65d21","-.")}
    for c in s["components"]:
        if c["id"] in seen or not c["source"]:raise ValueError("duplicate or unsourced component")
        seen.add(c["id"]);x,y,w,h=c["box"]
        if w<=0 or h<=0 or min(x,y)<0 or max(x+w,y+h)>1:raise ValueError("invalid component box")
        box=Rectangle((x,y),w,h,facecolor="#edf3f5",edgecolor="#365668")
        box.set_gid(prefix+c["id"]);ax.add_patch(box);ax.text(x+w/2,y+h/2,c["label"],ha="center",va="center").set_gid(prefix+c["id"]+"-label")
        for p in c["ports"]:
            k=c["id"]+"."+p["id"];t=p["offset"]
            if k in ports or not 0<=t<=1 or p["kind"] not in styles or p["direction"] not in ("in","out","both"):raise ValueError("bad port "+k)
            point={"L":(x,y+t*h),"R":(x+w,y+t*h),"T":(x+t*w,y+h),"B":(x+t*w,y)}[p["side"]]
            ports[k]=(point,p);ax.plot(*point,marker="o",color="#29424e",ms=3)
            ax.annotate(p["id"],point,xytext=(2,4),textcoords="offset points",fontsize=7)
    connected=set()
    for e in s["connections"]:
        if not e["source"] or e["id"] in seen:raise ValueError("unsourced or duplicate connection")
        seen.add(e["id"])
        a,pa=ports[e["from"]];b,pb=ports[e["to"]]
        if pa["direction"]=="in" or pb["direction"]=="out" or pa["kind"]!=pb["kind"]:raise ValueError("incompatible port directions/types: "+e["id"])
        color,ls=styles[pa["kind"]];pts=[a,*e.get("via",[]),b]
        state=dict(status="active",source=e["source"]) if mode is None else mode["states"][e["id"]]
        status=state["status"]
        if status not in ("active","inactive","unknown") or not state["source"].strip():raise ValueError("unsupported or unsourced link state: "+e["id"])
        if status!="active":color,ls="#87959a",(":" if status=="unknown" else "-")
        if mode and state.get("label"):
            segment=max(zip(pts,pts[1:]),key=lambda pair:math.dist(*pair))
            midpoint=tuple((a+b)/2 for a,b in zip(*segment))
            ax.annotate(state["label"],state.get("label_xy",midpoint),xytext=(0,5),textcoords="offset points",ha="center",fontsize=8,
                        color="#244452",bbox=dict(fc="white",ec="none",pad=1)).set_gid(prefix+e["id"]+"-label")
        for i,(u,v) in enumerate(zip(pts,pts[1:])):
            if tuple(u)==tuple(v):raise ValueError("zero-length route segment")
            if not all(0<=value<=1 for point in (u,v) for value in point):raise ValueError("route outside canvas")
            for component in s["components"]:
                if crosses_interior(u,v,component["box"]):
                    check.append(f"{e['id']} segment {i+1} crosses {component['id']} interior; check port and reroute")
            ar=FancyArrowPatch(u,v,arrowstyle="-|>" if status=="active" and i==len(pts)-2 else "-",mutation_scale=12,color=color,linestyle=ls,linewidth=1.5,zorder=2 if status=="active" else .75)
            ar.set_gid(prefix+e["id"]+"-seg"+str(i));ax.add_patch(ar)
        connected.update((e["from"],e["to"]));links.append(dict(e,kind=pa["kind"],polyline=pts,state=status,state_evidence=state))
    for k,(_,p) in ports.items():
        if k not in connected and not p.get("open_reason"):check.append(k+": unconnected; verify source")
    for kind in dict.fromkeys(e["kind"] for e in links):
        color,ls=styles[kind];ax.plot([],[],color=color,linestyle=ls,label=kind)
    if links and mode is None:ax.legend(loc="upper center",bbox_to_anchor=(.5,0),ncol=3)
    overlaps=[]
    for u,v in combinations(links,2):
        if u["state"]!="active" or v["state"]!="active":continue
        for a,b in zip(u["polyline"],u["polyline"][1:]):
            for c,d in zip(v["polyline"],v["polyline"][1:]):
                span=shared_span(a,b,c,d)
                if span is None:continue
                bus=u.get("bus")
                source=s.get("buses",{}).get(bus) if bus else None
                declared=bool(bus and bus==v.get("bus") and u["kind"]==v["kind"] and isinstance(source,str) and source.strip())
                overlaps.append(dict(links=[u["id"],v["id"]],span=span,bus=bus if declared else None,
                                     source=s["buses"][bus] if declared else None))
                if not declared:check.append(f"{u['id']} and {v['id']} share an active drawn segment {span}; separate routes unless the source identifies a common bus")
    if mode:
        from matplotlib.lines import Line2D
        keys=[Line2D([0],[0],color=styles[k][0],ls=styles[k][1],label=k+" active →") for k in dict.fromkeys(e["kind"] for e in links if e["state"]=="active")]
        for status in ("inactive","unknown"):
            if any(e["state"]==status for e in links):
                keys.append(Line2D([0],[0],color="#87959a",ls=":" if status=="unknown" else "-",label=status+" (no asserted flow)"))
        if keys:ax.legend(handles=keys,loc="upper center",bbox_to_anchor=(.5,0),ncol=2,fontsize=8,frameon=False)
    return dict(components=s["components"],connections=links,review=check,overlaps=overlaps)

mode_list=s.get("operating_modes")
if mode_list is not None:
    if not mode_list or any(not m["id"].strip() or not m["label"].strip() or not m["source"].strip() for m in mode_list):
        raise ValueError("each operating mode requires an ID, short scientific condition label and its source")
    if len({m["id"] for m in mode_list})!=len(mode_list):raise ValueError("duplicate operating-mode ID")
    cols=min(2,len(mode_list));rows=math.ceil(len(mode_list)/cols)
    fig,axes=plt.subplots(rows,cols,squeeze=False,figsize=s.get("size",[6*cols,4*rows]),layout="constrained")
    if s.get("title"):fig.suptitle(s["title"],fontweight="bold")
    panels=[]
    for ax,mode in zip(axes.flat,mode_list):
        panels.append(dict(id=mode["id"],label=mode["label"],source=mode["source"],**render_panel(ax,mode)))
    for ax in list(axes.flat)[len(mode_list):]:ax.set_visible(False)
    report=dict(panels=panels,review=[{"mode":p["id"],"message":v} for p in panels for v in p["review"]])
else:
    fig,ax=plt.subplots(figsize=s.get("size",[9,5]),layout="constrained")
    report=render_panel(ax,None)
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("figure."+ext),dpi=s.get("dpi",220))
(out/"ports-map.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
