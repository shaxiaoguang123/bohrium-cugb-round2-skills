"""Render a long-form scientific table as faceted plots with record-level provenance."""
import csv,json,math,sys
from line_sampling import prepare, draw_segments, add_strip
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
line_map={};artists={};colors=dict(zip(groups,plt.cm.tab20.colors*max(1,math.ceil(len(groups)/20))))
for i,(ax,p) in enumerate(zip(axes[0],panels)):
    if p["kind"] not in ("scatter","line","bar"):raise ValueError("unsupported panel type")
    yscale=p.get("yscale","linear")
    if yscale not in ("linear","log") or (yscale=="log" and p["kind"]=="bar"):raise ValueError("invalid scale for panel encoding")
    bounds=p.get("interval")
    if bounds and (len(bounds)!=2 or p.get("error") or not p.get("error_kind")):raise ValueError("specify lower and upper interval columns, uncertainty kind, and no symmetric error")
    ax.set_yscale(yscale)
    sub=[(j,r) for j,r in enumerate(rows,1) if all(r[k]==v for k,v in p.get("where",{}).items())]
    sampled = "sampling" in p
    if sampled and p["kind"] != "line":raise ValueError("sampling is a line-panel option")
    if not sub:raise ValueError("panel filter has no measured records")
    tracks = prepare(cfg.parent, s, p, sub) if sampled else {}
    if sampled and not any(slot["state"] == "observed" for slots in tracks.values() for slot in slots.values()):
        raise ValueError("all measurements missing; a numeric series requires observed data")
    cats=list(dict.fromkeys(r[p["x"]] for _,r in sub));active=[g for g in groups if any(r[s["series"]]==g for _,r in sub)]
    if sampled:
        active = list(dict.fromkeys([*active, *tracks]))
        for g in active:
            if g not in colors: colors[g] = plt.cm.tab20.colors[len(colors) % 20]
        plan = p["sampling"].get("schedule")
        panel_record = dict(csv=s["csv"], data_records="first data record=1; header excluded",
                            where=p.get("where",{}), x_field=p["x"], y_field=p["y"],
                            xlabel=p["xlabel"], ylabel=p["ylabel"], schedule=plan,
                            schedule_where=(plan.get("where",p.get("where",{})) if plan else None),
                            missing_values=p["sampling"].get("missing_values",[]), source=p["sampling"].get("source"),
                            series={}, missing_marks=[])
        line_map[f"p{i+1}"] = panel_record
    for j,g in enumerate(active):
        symbols=("o","s","^","D","v","P","X","<",">","h")
        marker=symbols[list(colors).index(g)%len(symbols)] if sampled else "o"
        pairs=[(k,r) for k,r in sub if r[s["series"]]==g];points=[]
        for k,r in pairs:
            if sampled and tracks[g][float(r[p["x"]])]["state"] != "observed":continue
            y=float(r[p["y"]]);x=r[p["x"]];err=float(r[p["error"]]) if p.get("error") else None
            if not math.isfinite(y) or err is not None and (not math.isfinite(err) or err<0):raise ValueError("invalid record "+str(k))
            low,high=y,y
            if bounds:
                low,high=(float(r[key]) for key in bounds)
            elif err is not None:low,high=y-err,y+err
            if not (math.isfinite(low) and math.isfinite(high) and low<=y<=high):raise ValueError(f"limits do not bracket record {k}")
            if yscale=="log" and low<=0:raise ValueError(f"log scale cannot show lower bound at record {k}")
            xp=(cats.index(x)+(j-(len(active)-1)/2)*.8/len(active)) if p["kind"]=="bar" else float(x)
            if not math.isfinite(xp):raise ValueError("invalid x")
            ident=f"p{i+1}-record{k}";points.append((xp,y));artists[ident]=dict(csv=s["csv"],record=k,x_field=p["x"],y_field=p["y"],x=x,y=y,series=g,error=err,error_kind=p.get("error_kind"),lower=low,upper=high,interval_fields=bounds,scale=yscale)
            if p["kind"]=="bar":
                if sum(r2[p["x"]]==x for _,r2 in pairs)>1:raise ValueError("aggregate repeated categories before bar plotting")
                artist=ax.bar(xp,y,width=.76/len(active),color=colors[g])[0]
            else:artist=ax.scatter(xp,y,color=colors[g],s=24,marker=marker)
            artist.set_gid(ident)
            if err is not None or bounds:
                if not p.get("error_kind"):raise ValueError("provide source definition of uncertainty")
                ax.errorbar(xp,y,yerr=[[y-low],[high-y]],fmt="none",ecolor=colors[g],capsize=3)
        if p["kind"]=="line":
            points.sort()
            if len({x for x,y in points})!=len(points):raise ValueError("multiple observations at same x; clarify aggregation")
            if sampled:
                slots = tracks[g]
                panel_record["series"][g] = dict(slots=sorted(slots.values(), key=lambda slot:slot["x"]),
                                                 segments=draw_segments(ax, slots, colors[g], f"p{i+1}-s{j+1}"))
            else:ax.plot(*zip(*points),color=colors[g])
        if sampled and not points:continue
        ax.plot([],[],marker="s" if p["kind"]=="bar" else marker,ls="-" if p["kind"]=="line" else "",color=colors[g],label=g)
    if p["kind"]=="bar":ax.set_xticks(range(len(cats)),cats)
    ax.set(xlabel=p["xlabel"],ylabel=p["ylabel"],title=p["title"]);ax.legend()
    if sampled:
        panel_record["missing_marks"] = add_strip(fig,ax,tracks,colors,i+1,p["xlabel"],
                                                  p["sampling"].get("label","Missing observations"))
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("panels."+ext),dpi=s.get("dpi",240))
(out/"point-map.json").write_text(json.dumps(artists,ensure_ascii=False,indent=2))

if line_map:(out/"line-map.json").write_text(json.dumps(line_map,ensure_ascii=False,indent=2))
