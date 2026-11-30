"""Compose a one-page graphical abstract with an evidence-backed result panel."""
import csv,json,math,sys,textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
cfg=Path(sys.argv[1]);s=json.loads(cfg.read_text());out=Path(sys.argv[2])
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
fig=plt.figure(figsize=s.get("size",[11,5.5]),layout="constrained")
grid=fig.add_gridspec(2,3,width_ratios=[1,1,1.45],height_ratios=[3,1])
fig.suptitle(s["title"],fontsize=16,weight="bold")
mapping={}
for col,key in enumerate(("question","method","result","conclusion")):
    row=s[key]
    if not row["source"] or not row["text"].strip():raise ValueError("missing evidence for "+key)
    ax=fig.add_subplot(grid[0,col] if col<3 else grid[1,:]);ax.set_axis_off()
    ax.set_title(row.get("heading",key.title()),loc="left",color="#24616c",fontsize=11)
    width=24 if col<2 else 38 if col==2 else 95
    ax.text(0,.97,textwrap.fill(row["text"],width),va="top",wrap=False,transform=ax.transAxes,fontsize=10)
    mapping[key]=dict(row)
    if key=="method" and row.get("steps"):
        steps=row["steps"]
        if len(steps)>4:raise ValueError("select up to four supported method steps")
        for i,step in enumerate(steps):
            if not step["source"]:raise ValueError("missing step source")
            y=.63-i*.15
            ax.text(.05,y,step["label"],va="center",bbox=dict(boxstyle="round,pad=.3",facecolor="#e6f2ed",edgecolor="none"),transform=ax.transAxes,fontsize=9)
            if i:ax.add_patch(FancyArrowPatch((.02,y+.12),(.02,y+.02),transform=ax.transAxes,arrowstyle="->",mutation_scale=9))
    if key=="result" and row.get("series"):
        c=row["series"]
        with (cfg.parent/c["csv"]).open(encoding="utf-8-sig",newline="") as f:obs=list(csv.DictReader(f))
        vals=[float(o[c["value"]]) for o in obs]
        if not vals or not all(map(math.isfinite,vals)):raise ValueError("unusable result data")
        cats=[o[c["category"]] for o in obs]
        if len(cats)!=len(set(cats)):raise ValueError("summarize repeats with the appropriate experimental unit first")
        chart=ax.inset_axes([.13,.12,.83,.52]);bars=chart.bar(range(len(cats)),vals,color="#45858c");chart.set_xticks(range(len(cats)),cats);chart.set_ylabel(c["ylabel"],fontsize=8)
        for i,b in enumerate(bars,2):b.set_gid("result-record-"+str(i))
        chart.tick_params(labelsize=8);chart.spines[["right","top"]].set_visible(False)
        mapping["result"]["source_records"]=[dict(csv_record=i,category=k,value=v) for i,(k,v) in enumerate(zip(cats,vals),2)]
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("abstract."+ext),dpi=s.get("dpi",240))
(out/"panel-map.json").write_text(json.dumps(mapping,ensure_ascii=False,indent=2))
