"""Render a long-form scientific table as faceted plots with record-level provenance."""
import csv,json,math,sys
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
cfg=Path(sys.argv[1]);s=json.loads(cfg.read_text());out=Path(sys.argv[2])
with (cfg.parent/s["csv"]).open(encoding="utf-8-sig",newline="") as f:rows=list(csv.DictReader(f))
panels=s["panels"];groups=list(dict.fromkeys(r[s["series"]] for r in rows))
if not groups or not panels:raise ValueError("empty series or panels")
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
fig,axes=plt.subplots(1,len(panels),squeeze=False,figsize=s.get("size",[4.5*len(panels),4]),layout="constrained")
artists={};colors=dict(zip(groups,plt.cm.tab20.colors*max(1,math.ceil(len(groups)/20))))
for i,(ax,p) in enumerate(zip(axes[0],panels)):
    if p["kind"] not in ("scatter","line","bar"):raise ValueError("unsupported panel type")
    sub=[(j,r) for j,r in enumerate(rows,1) if all(r[k]==v for k,v in p.get("where",{}).items())]
    if not sub:raise ValueError("panel filter has no records")
    cats=list(dict.fromkeys(r[p["x"]] for _,r in sub));active=[g for g in groups if any(r[s["series"]]==g for _,r in sub)]
    for j,g in enumerate(active):
        pairs=[(k,r) for k,r in sub if r[s["series"]]==g];points=[]
        for k,r in pairs:
            y=float(r[p["y"]]);x=r[p["x"]];err=float(r[p["error"]]) if p.get("error") else None
            if not math.isfinite(y) or err is not None and (not math.isfinite(err) or err<0):raise ValueError("invalid record "+str(k))
            xp=(cats.index(x)+(j-(len(active)-1)/2)*.8/len(active)) if p["kind"]=="bar" else float(x)
            if not math.isfinite(xp):raise ValueError("invalid x")
            ident=f"p{i+1}-record{k}";points.append((xp,y));artists[ident]=dict(csv=s["csv"],record=k,x_field=p["x"],y_field=p["y"],x=x,y=y,series=g,error=err,error_kind=p.get("error_kind"))
            if p["kind"]=="bar":
                if sum(r2[p["x"]]==x for _,r2 in pairs)>1:raise ValueError("aggregate repeated categories before bar plotting")
                artist=ax.bar(xp,y,width=.76/len(active),color=colors[g])[0]
            else:artist=ax.scatter(xp,y,color=colors[g],s=24)
            artist.set_gid(ident)
            if err is not None:
                if not p.get("error_kind"):raise ValueError("provide source definition of uncertainty")
                ax.errorbar(xp,y,yerr=err,fmt="none",ecolor=colors[g],capsize=3)
        if p["kind"]=="line":
            points.sort()
            if len({x for x,y in points})!=len(points):raise ValueError("multiple observations at same x; clarify aggregation")
            ax.plot(*zip(*points),color=colors[g])
        ax.plot([],[],marker="s" if p["kind"]=="bar" else "o",ls="-" if p["kind"]=="line" else "",color=colors[g],label=g)
    if p["kind"]=="bar":ax.set_xticks(range(len(cats)),cats)
    ax.set(xlabel=p["xlabel"],ylabel=p["ylabel"],title=p["title"]);ax.legend()
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("panels."+ext),dpi=s.get("dpi",240))
(out/"point-map.json").write_text(json.dumps(artists,ensure_ascii=False,indent=2))
