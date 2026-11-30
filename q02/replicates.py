"""Plot independent-unit means, raw data and explicit SD/SEM from long-form CSV."""
import csv,json,math,statistics,sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

spec=Path(sys.argv[1]);cfg=json.loads(spec.read_text());out=Path(sys.argv[2])
if cfg["error"] not in ("SD","SEM"):raise ValueError("declare SD or SEM")
groups={};seen=set()
with (spec.parent/cfg["csv"]).open(encoding="utf-8-sig",newline="") as f:
    for index,row in enumerate(csv.DictReader(f),2):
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
    err=statistics.stdev(values) if n>1 else None
    if err is not None and cfg["error"]=="SEM":err/=math.sqrt(n)
    for j,v in enumerate(obs):
        dot=ax.scatter(x+.17*(2*j/max(1,n-1)-1) if n>1 else x,v["value"],s=18,color="#458998")
        dot.set_gid("source-record-"+str(v["record"]))
    ax.errorbar(x,mean,yerr=err,fmt="D",color="#25334d",capsize=5)
    ledger.append(dict(group=group,n=n,mean=mean,error=err,kind=cfg["error"],column=cfg["value"],rows=obs))
ax.set_xticks(range(len(groups)),list(groups))
ax.set(ylabel=cfg["ylabel"],title=cfg.get("title",""))
ax.set_xlabel("Points: independent units   |   Diamonds: mean ± "+cfg["error"])
out.mkdir(exist_ok=True,parents=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("figure."+ext),dpi=cfg.get("dpi",220))
(out/"series-map.json").write_text(json.dumps({"csv":cfg["csv"],"groups":ledger},ensure_ascii=False,indent=2))
