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
def route_ports(a,pa,b,pb,components,gap):
    from heapq import heappop,heappush
    if not 0<gap<.1:raise ValueError("clearance must be between 0 and .1 canvas units")
    normals={"L":(-1,0),"R":(1,0),"B":(0,-1),"T":(0,1)}
    def stub(pt,side):
        dx,dy=normals[side]
        return round(pt[0]+gap*dx,8),round(pt[1]+gap*dy,8)
    start,goal=stub(a,pa["side"]),stub(b,pb["side"])
    boxes=[c["box"] for c in components]
    if any(crosses_interior(u,v,box) for u,v in [(a,start),(goal,b)] for box in boxes):
        raise ValueError("another component blocks the port exit")
    xs={start[0],goal[0]};ys={start[1],goal[1]}
    for x,y,w,h in boxes:
        xs.update((round(x-gap,8),round(x+w+gap,8)));ys.update((round(y-gap,8),round(y+h+gap,8)))
    xs=sorted(x for x in xs if 0<=x<=1);ys=sorted(y for y in ys if 0<=y<=1)
    if any(not 0<=n<=1 for n in (*start,*goal)):raise ValueError("port exits outside canvas")
    origin=(xs.index(start[0]),ys.index(start[1]),"")
    todo=[(0.,origin)];dist={origin:0.};prev={}
    while todo:
        cost,state=heappop(todo)
        if cost!=dist[state]:continue
        i,j,axis=state;pt=(xs[i],ys[j])
        if pt==goal:
            path=[b,pt]
            while state in prev:
                state=prev[state];path.append((xs[state[0]],ys[state[1]]))
            path.append(a);path.reverse();simple=[]
            for pt in path:
                if simple and pt==simple[-1]:continue
                if len(simple)>1 and ((simple[-2][0]==simple[-1][0]==pt[0]) or (simple[-2][1]==simple[-1][1]==pt[1])):simple.pop()
                simple.append(pt)
            return simple
        for di,dj,orient in [(1,0,"x"),(0,1,"y"),(-1,0,"x"),(0,-1,"y")]:
            ni,nj=i+di,j+dj
            if not (0<=ni<len(xs) and 0<=nj<len(ys)):continue
            dest=(xs[ni],ys[nj])
            if any(crosses_interior(pt,dest,box) for box in boxes):continue
            step=abs(pt[0]-dest[0])+abs(pt[1]-dest[1])+(.025 if axis and axis!=orient else 0)
            nxt=(ni,nj,orient);new=cost+step
            if new<dist.get(nxt,float("inf")):dist[nxt]=new;prev[nxt]=state;heappush(todo,(new,nxt))
    raise ValueError("no orthogonal path found; rearrange drawing or specify verified via points")
connected=set()
for e in s["connections"]:
    if not e["source"] or e["id"] in seen:raise ValueError("unsourced or duplicate connection")
    seen.add(e["id"])
    a,pa=ports[e["from"]];b,pb=ports[e["to"]]
    if pa["direction"]=="in" or pb["direction"]=="out" or pa["kind"]!=pb["kind"]:raise ValueError("incompatible port directions/types: "+e["id"])
    color,ls=styles[pa["kind"]];pts=[a,*e.get("via",[]),b]
    if e.get("route")=="orthogonal":
        if "via" in e:raise ValueError("choose manual via or orthogonal router")
        pts=route_ports(a,pa,b,pb,s["components"],float(s.get("clearance",.025)))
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
