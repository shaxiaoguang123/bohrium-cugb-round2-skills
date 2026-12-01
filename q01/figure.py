"""Render an authored, source-linked diagram or XY data specification."""
import argparse,csv,json,math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
p=argparse.ArgumentParser()
p.add_argument("spec",type=Path);p.add_argument("out",type=Path)
a=p.parse_args();s=json.loads(a.spec.read_text());out=a.out;out.mkdir(exist_ok=True,parents=True)
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
fig,ax=plt.subplots(figsize=s.get("size",[9,5]),layout="constrained")
ledger={}
def record(item,artist):
    key=item["id"]
    if key in ledger or not item["source"]:raise ValueError("duplicate ID or missing source: "+key)
    ledger[key]=item["source"];artist.set_gid(key)
if "series" in s:
    for t in s["series"]:
        path=a.spec.parent/t["csv"]
        with path.open(encoding="utf-8-sig",newline="") as stream:rows=list(csv.DictReader(stream))
        x=[float(r[t["x"]]) for r in rows];y=[float(r[t["y"]]) for r in rows]
        if not x or not all(map(math.isfinite,x+y)):raise ValueError("missing/nonfinite observations: "+t["id"])
        style=t.get("kind","scatter")
        if style=="line": artist,=ax.plot(x,y,marker="o",label=t["label"])
        elif style=="scatter":artist=ax.scatter(x,y,label=t["label"])
        else:raise ValueError("use case-specific plotting code for this encoding")
        record(t,artist)
        if t.get("error"):
            err=[float(r[t["error"]]) for r in rows]
            if any(e<0 or not math.isfinite(e) for e in err):raise ValueError("invalid uncertainty")
            ax.errorbar(x,y,yerr=err,fmt="none",ecolor="0.3",capsize=3)
    ax.set(xlabel=s["xlabel"],ylabel=s["ylabel"]);ax.legend()
else:
    ax.set(xlim=(0,1),ylim=(0,1));ax.axis("off");nodes={}
    for n in s["nodes"]:
        x,y=n["xy"];w,h=n.get("wh",[.22,.13])
        if not (w>0 and h>0 and w/2<=x<=1-w/2 and h/2<=y<=1-h/2):raise ValueError("out of bounds "+n["id"])
        patch=FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0.006",facecolor=n.get("fill","#e7f1f3"),edgecolor="#245066",zorder=3)
        ax.add_patch(patch);record(n,patch);nodes[n["id"]]=(n["xy"],patch)
        label=ax.text(x,y,n["label"],ha="center",va="center",zorder=4,fontsize=n.get("fontsize",11))
        label.set_gid(n["id"]+"-label")
    styles={"flow":"-|>","activation":"-|>","inhibition":"-[","association":"-","transport":"->"}
    for e in s["edges"]:
        (u,pa),(v,pb)=nodes[e["from"]],nodes[e["to"]]
        ar=FancyArrowPatch(u,v,patchA=pa,patchB=pb,arrowstyle=styles[e["type"]],mutation_scale=13,connectionstyle="arc3,rad="+str(e.get("bend",0)),linestyle="--" if e.get("uncertain") else "-",color="#364952",zorder=2)
        if "return_y" in e:
            from matplotlib.path import Path as DrawPath
            lane=e["return_y"]
            hu=pa.get_height()/2;hv=pb.get_height()/2
            offset=.035 if u==v else 0.
            points=[(u[0]-offset,u[1]+hu),(u[0]-offset,lane),(v[0]+offset,lane),(v[0]+offset,v[1]+hv)]
            ar=FancyArrowPatch(path=DrawPath(points),arrowstyle=styles[e["type"]],mutation_scale=13,
                               linestyle="--" if e.get("uncertain") else "-",color="#364952",zorder=2)
        if e.get("label"):
            xy=e.get("label_xy",[(u[0]+v[0])/2,e.get("return_y",(u[1]+v[1])/2)])
            ax.annotate(e["label"],xy,xytext=(0,3),textcoords="offset points",ha="center",fontsize=8,
                        bbox=dict(fc="white",ec="none",pad=1)).set_gid(e["id"]+"-label")
        ax.add_patch(ar);record(e,ar)
ax.set_title(s.get("title",""))
if s.get("legend"):fig.text(.02,.01,s["legend"],fontsize=9)
for ext in ("svg","pdf","png"):fig.savefig(out/("figure."+ext),dpi=s.get("dpi",220))
(out/"evidence.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2))
