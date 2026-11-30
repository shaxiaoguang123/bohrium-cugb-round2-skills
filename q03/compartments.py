"""Render descriptive, evidence-linked physiology in explicitly named compartments."""
import json,sys,textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch,Rectangle
s=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2])
zones=s["compartments"];ids=[z["id"] for z in zones]
if not ids or len(set(ids))!=len(ids):raise ValueError("duplicate or missing compartment")
groups={z:[] for z in ids}; ledger={}; patches={}
def record(item):
    k=item["id"]
    if k in ledger or not item["source"]:raise ValueError("missing source or duplicate ID "+k)
    ledger[k]=item
for z in zones:record(z)
for n in s["nodes"]:record(n);groups[n["compartment"]].append(n)
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
height=max(len(g) for g in groups.values())+1
fig,ax=plt.subplots(figsize=(max(7,2.8*len(ids)),max(4,1.4*height)),layout="constrained")
ax.set(xlim=(0,len(ids)),ylim=(-.45,height));ax.axis("off")
for x,z in enumerate(zones):
    ax.add_patch(Rectangle((x+.02,0),.96,height-.05,facecolor="#f0f5f5" if x%2==0 else "#f5f1ea",edgecolor="#afbcbe"))
    ax.text(x+.5,height-.25,z["label"],ha="center",va="center",weight="bold")
    members=groups[z["id"]]
    for i,n in enumerate(members):
        y=(height-.55)*(len(members)-i)/(len(members)+1)
        obj=ax.text(x+.5,y,textwrap.fill(n["label"],18),ha="center",va="center",bbox=dict(boxstyle="round,pad=.4",fc="white",ec="#526978"),zorder=4)
        obj.set_gid(n["id"]);patches[n["id"]]=obj
fig.canvas.draw()
styles={"activation":("-|>","#116d66"),"inhibition":("-[","#ad463d"),"binding":("-","#665c81"),"transport":("->","#2d5792")}
used=[]
for e in s["edges"]:
    record(e);a,b=[patches[e[k]] for k in ("from","to")]
    if a is b:raise ValueError("draw a source-anchored self-loop explicitly")
    kind=e["type"];arrow,color=styles[kind]
    if kind=="transport" and ledger[e["from"]]["compartment"]==ledger[e["to"]]["compartment"]:raise ValueError("transport endpoints need distinct location records")
    style="--" if e.get("indirect") else "-"
    patch=FancyArrowPatch(a.get_position(),b.get_position(),patchA=a.get_bbox_patch(),patchB=b.get_bbox_patch(),arrowstyle=arrow,connectionstyle=f"arc3,rad={e.get('bend',0)}",color=color,linestyle=style,mutation_scale=13,linewidth=1.6,zorder=3)
    patch.set_gid(e["id"]);ax.add_patch(patch)
    key=(kind,style)
    if key not in used:used.append(key)
for i,(kind,style) in enumerate(used):
    x=i*len(ids)/len(used)+.02;arrow,color=styles[kind]
    ax.add_patch(FancyArrowPatch((x,-.19),(x+.19,-.19),arrowstyle=arrow,color=color,linestyle=style,mutation_scale=11))
    ax.text(x+.21,-.19,kind+(" (indirect)" if style=="--" else ""),va="center",fontsize=8)
out.mkdir(exist_ok=True,parents=True)
for ext in ("svg","png","pdf"):fig.savefig(out/("figure."+ext),dpi=200)
(out/"mechanism-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2))
