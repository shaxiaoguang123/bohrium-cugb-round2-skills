"""Render descriptive, evidence-linked physiology in explicitly named compartments."""
import json,sys,textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch,Rectangle
import math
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
entity_shapes={"gene":"round,pad=.45","protein":"round4,pad=.5","complex":"square,pad=.45","metabolite":"circle,pad=.35","other":"round,pad=.4"}
height=max(len(g) for g in groups.values())+1
fig,ax=plt.subplots(figsize=(max(7,2.8*len(ids)),max(4,1.4*height)),layout="constrained")
ax.set(xlim=(0,len(ids)),ylim=(-.45,height));ax.axis("off")
for x,z in enumerate(zones):
    region=Rectangle((x+.02,0),.96,height-.05,facecolor="#f0f5f5" if x%2==0 else "#f5f1ea",edgecolor="#afbcbe")
    region.set_gid(z["id"]);ax.add_patch(region)
    ax.text(x+.5,height-.25,z["label"],ha="center",va="center",weight="bold")
    members=groups[z["id"]]
    for i,n in enumerate(members):
        y=(height-.55)*(len(members)-i)/(len(members)+1)
        obj=ax.text(x+.5,y,textwrap.fill(n["label"],18),ha="center",va="center",fontstyle="italic" if n.get("kind")=="gene" and n.get("italic",False) else "normal",bbox=dict(boxstyle=entity_shapes[n.get("kind","other")],fc=n.get("fill","white"),ec="#526978"),zorder=4)
        obj.set_gid(n["id"]);patches[n["id"]]=obj
fig.canvas.draw()
styles={"activation":("-|>","#116d66"),"inhibition":("-[","#ad463d"),"binding":("-","#665c81"),"transport":("->","#2d5792")}
styles.update(modification=("->","#755294"),recruitment=("->","#ab7419"),association=("-","#665c81"),cleavage=("->","#725e60"))
used=[]
for e in s["edges"]:
    record(e);a,b=[patches[e[k]] for k in ("from","to")]

    kind=e["type"];arrow,color=styles[kind]
    if kind=="transport" and ledger[e["from"]]["compartment"]==ledger[e["to"]]["compartment"]:raise ValueError("transport endpoints need distinct location records")
    style="--" if e.get("indirect") else "-"
    u=a.get_position();v=b.get_position()
    if a is b:
        from matplotlib.path import Path as MplPath
        x,y=u
        bbox=a.get_bbox_patch().get_window_extent(fig.canvas.get_renderer()).transformed(ax.transData.inverted())
        right=bbox.x1;dy=bbox.height*.24
        reach=min(.34,max(.1,len(ids)-right-.04))
        path=MplPath([(right,y+dy),(right+reach,y+.44),(right+reach,y-.44),(right,y-dy)],[1,4,4,4])
        patch=FancyArrowPatch(path=path,arrowstyle=arrow,color=color,linestyle=style,mutation_scale=13,linewidth=1.6,zorder=3)
        label_point=(right+reach*.55,y)
    else:
        patch=FancyArrowPatch(u,v,patchA=a.get_bbox_patch(),patchB=b.get_bbox_patch(),arrowstyle=arrow,connectionstyle=f"arc3,rad={e.get('bend',0)}",color=color,linestyle=style,mutation_scale=13,linewidth=1.6,zorder=3)
        label_point=((u[0]+v[0])/2,(u[1]+v[1])/2)
    patch.set_gid(e["id"]);ax.add_patch(patch)
    if e.get("label"):
        label=ax.annotate(e["label"],e.get("label_xy",label_point),textcoords="offset points",xytext=(3,3),fontsize=8,color=color,bbox=dict(fc="white",ec="none",alpha=.90),zorder=5)
        label.set_gid(e["id"]+"-label")
    key=(kind,style)
    if key not in used:used.append(key)
# Place legend entries in a reserved band; draw the actual endpoint, not a color swatch.
legend_cols=max(1,min(len(used),len(ids)*2))
legend_rows=math.ceil(len(used)/legend_cols)
ax.set_ylim(-.27*(legend_rows+1),height)
for i,(kind,style) in enumerate(used):
    col=i%legend_cols;row=i//legend_cols
    x=col*len(ids)/legend_cols+.02;y=-.17-row*.27;arrow,color=styles[kind]
    ax.add_patch(FancyArrowPatch((x,y),(x+.12,y),arrowstyle=arrow,color=color,linestyle=style,mutation_scale=11))
    ax.text(x+.14,y,kind+(" (indirect)" if style=="--" else ""),va="center",fontsize=8)
kinds=list(dict.fromkeys(n["kind"] for n in s["nodes"] if "kind" in n))
for i,k in enumerate(kinds):
    ax.text((i+.5)*len(ids)/len(kinds),-.19-legend_rows*.27,k,ha="center",va="center",fontsize=7,
            bbox=dict(boxstyle=entity_shapes[k],fc="white",ec="#526978"))
out.mkdir(exist_ok=True,parents=True)
for ext in ("svg","png","pdf"):fig.savefig(out/("figure."+ext),dpi=200)
(out/"mechanism-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2))
