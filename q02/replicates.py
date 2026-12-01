"""Plot independent-unit means, raw data and explicit SD/SEM from long-form CSV."""
import csv,json,math,statistics,sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats

spec=Path(sys.argv[1]);cfg=json.loads(spec.read_text());out=Path(sys.argv[2])
display=cfg.get("display","mean")
if display not in ("mean","box"):raise ValueError("unknown display")
if display=="mean" and cfg.get("error") not in ("SD","SEM"):raise ValueError("declare SD or SEM")
if display=="box" and cfg.get("error"):raise ValueError("box/whisker summaries must not be described as SD or SEM")
groups={};seen=set()
with (spec.parent/cfg["csv"]).open(encoding="utf-8-sig",newline="") as f:
    for index,row in enumerate(csv.DictReader(f),2):
        if any(row[k]!=v for k,v in cfg.get("where",{}).items()):continue
        group=row[cfg["group"]];unit=row[cfg["unit_id"]];value=float(row[cfg["value"]])
        if not group or not unit or not math.isfinite(value):raise ValueError(f"invalid row {index}")
        if (group,unit) in seen:raise ValueError(f"repeated unit {unit} in {group}; resolve technical repeats before aggregation")
        seen.add((group,unit));groups.setdefault(group,[]).append(dict(record=index,unit=unit,value=value))
if not groups:raise ValueError("empty dataset")
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":cfg.get("font","DejaVu Sans")})
fig,ax=plt.subplots(layout="constrained",figsize=(max(5,len(groups)*1.3),4.2))
ledger=[]
for x,(group,obs) in enumerate(groups.items()):
    values=[v["value"] for v in obs];n=len(values);mean=statistics.mean(values)
    if display=="box":
        # Use the same statistics for the marks and for the exported numerical audit.
        stats=boxplot_stats(values,whis=1.5,autorange=False)[0]
        stats["label"]=group
        marks=ax.bxp([stats],positions=[x],widths=.52,showfliers=False,manage_ticks=False,patch_artist=True,
                     boxprops=dict(facecolor="#e2efed",edgecolor="#406b6a"),
                     medianprops=dict(color="#213c53",linewidth=2))
        for part,artists in marks.items():
            for k,artist in enumerate(artists):artist.set_gid(f"box-{x+1}-{part}-{k+1}")
        outside=[]
        for j,observation in enumerate(obs):
            v=observation["value"];is_flier=v<stats["whislo"] or v>stats["whishi"]
            if is_flier:outside.append(observation["record"])
            offset=.18*(2*j/(n-1)-1) if n>1 else 0
            dot=ax.scatter(x+offset,v,s=24,marker="x" if is_flier else "o",color="#943a34" if is_flier else "#32645e",zorder=4)
            dot.set_gid("source-record-"+str(observation["record"]))
        endpoints={}
        ordered=sorted(values)
        for key,qkey,quantile in [("whislo","q1",.25),("whishi","q3",.75)]:
            end=float(stats[key])
            records=[r["record"] for r in obs if r["value"]==end]
            if records:
                endpoints[key]=dict(value=end,basis="observed",source_records=records)
            else:
                # Matplotlib clamps to the quartile if no eligible observation extends the box.
                if end!=float(stats[qkey]):raise ValueError("unresolved whisker basis for "+key)
                rank=(n-1)*quantile;lo=math.floor(rank);hi=math.ceil(rank);fraction=rank-lo
                anchors=[dict(rank=index+1,value=ordered[index],weight=weight,
                              records_at_value=[r["record"] for r in obs if r["value"]==ordered[index]])
                         for index,weight in [(lo,1-fraction),(hi,fraction)] if weight]
                endpoints[key]=dict(value=end,basis="interpolated_box_edge",quartile=qkey,
                                    source_records=[],interpolation_anchors=anchors)
        ledger.append(dict(group=group,n=n,whisker_endpoints=endpoints,statistics={k:float(stats[k]) for k in ("q1","med","q3","whislo","whishi","iqr")},
                           whisker_rule="Tukey 1.5 IQR, autorange off",quartiles="linear percentiles",
                           outside_records=outside,column=cfg["value"],rows=obs))
        continue
    err=statistics.stdev(values) if n>1 else None
    if err is not None and cfg["error"]=="SEM":err/=math.sqrt(n)
    for j,v in enumerate(obs):
        dot=ax.scatter(x+.17*(2*j/max(1,n-1)-1) if n>1 else x,v["value"],s=18,color="#458998")
        dot.set_gid("source-record-"+str(v["record"]))
    ax.errorbar(x,mean,yerr=err,fmt="D",color="#25334d",capsize=5)
    ledger.append(dict(group=group,n=n,mean=mean,error=err,kind=cfg["error"],column=cfg["value"],rows=obs))
ax.set_xticks(range(len(groups)),list(groups))
ax.set(ylabel=cfg["ylabel"],title=cfg.get("title",""))
if display=="box":
    labels=[];has_interpolated=False
    for entry in ledger:
        text=f"{entry['group']} (n={entry['n']})"
        interpolated=[v["quartile"].upper() for v in entry["whisker_endpoints"].values() if v["basis"]=="interpolated_box_edge"]
        if interpolated:
            text+="\n"+"/".join(interpolated)+"*";has_interpolated=True
        labels.append(text)
    ax.set_xticks(range(len(groups)),labels)
    note="Box: Q1–Q3 and median   |   Points: observed units\nWhiskers: 1.5 IQR rule   |   × beyond whiskers"
    if has_interpolated:note+="\n* Whisker ends at an interpolated quartile."
    ax.set_xlabel(note,fontsize=10)
else:ax.set_xlabel("Points: independent units   |   Diamonds: mean ± "+cfg["error"])
out.mkdir(exist_ok=True,parents=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("figure."+ext),dpi=cfg.get("dpi",220))
(out/"series-map.json").write_text(json.dumps({"csv":cfg["csv"],"display":display,"filter":cfg.get("where",{}),"record_numbering":"header=1, first data record=2","groups":ledger},ensure_ascii=False,indent=2))
