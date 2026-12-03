"""Render descriptive, evidence-linked physiology in explicitly named compartments."""
import json,sys,textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch,Rectangle
import math,csv
from matplotlib.colors import Normalize,to_hex
from matplotlib.cm import ScalarMappable
s=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2])
zones=s["compartments"];ids=[z["id"] for z in zones]
if not ids or len(set(ids))!=len(ids):raise ValueError("duplicate or missing compartment")
groups={z:[] for z in ids}; ledger={}; patches={}
def record(item):
    k=item["id"]
    if k in ledger or not item["source"]:raise ValueError("missing source or duplicate ID "+k)
    ledger[k]=item
for z in zones:record(z)
interfaces={}
for n in s["nodes"]:
    record(n)
    if "interface" in n:
        pair=n["interface"]
        if "compartment" in n or not isinstance(pair,list) or len(pair)!=2 or any(z not in ids for z in pair):
            raise ValueError("declare exactly two existing compartments for an interface entity")
        left,right=sorted(ids.index(z) for z in pair)
        if right!=left+1:raise ValueError("an interface entity needs adjacent displayed compartments")
        interfaces.setdefault(right,[]).append(n)
    else:
        groups[n["compartment"]].append(n)
# Join measurements by the supplied stable entity key, never by display-name similarity.
encoding=s.get("measurement");measurements={}
if encoding:
    value_field=encoding["value"];id_field=encoding["key"];series_path=Path(sys.argv[1]).parent/encoding["csv"]
    with series_path.open(encoding="utf-8-sig",newline="") as data:
        for row_num,row in enumerate(csv.DictReader(data),1):
            if any(row[k]!=v for k,v in encoding.get("where",{}).items()):continue
            key=row[id_field]
            if not key or key in measurements:raise ValueError("ambiguous measurement key: "+key)
            value=float(row[value_field])
            if not math.isfinite(value):raise ValueError("nonfinite measurement")
            measurements[key]=(value,row_num)
    vmin,vmax=encoding["range"]
    if not vmin<vmax or not encoding["unit"] or not encoding["condition"]:raise ValueError("declare calibrated range, unit and condition")
    if not measurements or any(not vmin<=v<=vmax for v,_ in measurements.values()):raise ValueError("missing data or colour scale clips a source value")
    scale=Normalize(vmin,vmax);palette=plt.get_cmap(encoding.get("cmap","cividis"))
    for n in s["nodes"]:
        if "measurement_key" not in n:continue
        key=n["measurement_key"]
        if key in measurements:
            value,row_num=measurements[key];n["fill"]=to_hex(palette(scale(value)))
            n["measurement_source"]=dict(file=encoding["csv"],record=row_num,key=key,column=value_field,value=value,
                unit=encoding["unit"],condition=encoding["condition"],colour=n["fill"])
        else:n.update(fill="#eeeeee",measurement_source={"key":key,"status":"unreported"})
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
entity_shapes={"gene":"round,pad=.45","protein":"round4,pad=.5","complex":"square,pad=.45","metabolite":"circle,pad=.35","other":"round,pad=.4"}
height=max(len(g) for g in [*groups.values(),*interfaces.values()])+1
fig,ax=plt.subplots(figsize=(max(7,2.8*len(ids)),max(4,1.4*height)),layout="constrained")
ax.set(xlim=(0,len(ids)),ylim=(-.45,height));ax.axis("off")
for x,z in enumerate(zones):
    region=Rectangle((x+.02,0),.96,height-.05,facecolor="#f0f5f5" if x%2==0 else "#f5f1ea",edgecolor="#afbcbe")
    region.set_gid(z["id"]);ax.add_patch(region)
    ax.text(x+.5,height-.25,z["label"],ha="center",va="center",weight="bold")
# Compartment columns use centres at i+0.5. A membrane-spanning object sits on
# the actual interface, never arbitrarily assigned to the centre of either region.
bands=[(x+.5,groups[z["id"]]) for x,z in enumerate(zones)]
for boundary,members in interfaces.items():
    line=ax.plot([boundary,boundary],[0,height-.05],lw=2,color="#758999",zorder=1.5)[0]
    line.set_gid("boundary-"+str(boundary))
    bands.append((float(boundary),members))
# A cited feedback edge is drawn but does not reverse the primary reading order.
layout_mode=s.get("layout_order","input")
if layout_mode not in ("input","flow"):raise ValueError("layout_order must be input or flow")
if layout_mode=="flow":
    from graphlib import CycleError, TopologicalSorter
    for _,members in bands:
        nodes={n["id"]:n for n in members}
        parents={k:[] for k in nodes}
        for edge in s["edges"]:
            head,tail=edge["from"],edge["to"]
            if head not in nodes or tail not in nodes or head==tail:continue
            if edge.get("feedback") or edge["type"] in ("binding","association"):continue
            parents[tail].append(head)
        sorter=TopologicalSorter(parents)
        try:sorter.prepare()
        except CycleError as exc:
            raise ValueError("Cyclic directional claims: identify a source-backed feedback edge, or choose input order.") from exc
        order={key:i for i,key in enumerate(nodes)}
        placed=[]
        while sorter.is_active():
            ready=sorted(sorter.get_ready(),key=order.__getitem__)
            placed.extend(nodes[key] for key in ready)
            sorter.done(*ready)
        members[:]=placed
for centre,members in bands:
    for i,n in enumerate(members):
        y=(height-.55)*(len(members)-i)/(len(members)+1)
        n["drawn_position"]=[centre,y]
        obj=ax.text(centre,y,textwrap.fill(n["label"],18),ha="center",va="center",fontstyle="italic" if n.get("kind")=="gene" and n.get("italic",False) else "normal",bbox=dict(boxstyle=entity_shapes[n.get("kind","other")],fc=n.get("fill","white"),ec="#526978"),zorder=4)
        if encoding and "measurement_source" in n and "value" in n["measurement_source"]:
            rgb=palette(scale(n["measurement_source"]["value"]))[:3]
            obj.set_color("white" if sum(v*w for v,w in zip(rgb,(.2126,.7152,.0722)))<.48 else "#172226")
        obj.set_gid(n["id"]);patches[n["id"]]=obj
if encoding:
    fig.colorbar(ScalarMappable(norm=scale,cmap=palette),ax=ax,orientation="horizontal",shrink=.62,pad=.04,
                 label=encoding["condition"]+" · "+encoding["unit"]+"   |   grey: unreported")
fig.canvas.draw()
styles={"activation":("-|>","#116d66"),"inhibition":("-[,lengthB=0,widthB=.42","#ad463d"),"binding":("-","#665c81"),"transport":("->","#2d5792")}
styles.update(modification=("->","#755294"),recruitment=("->","#ab7419"),association=("-","#49545c"),cleavage=("->","#725e60"))
def relation_style(kind,indirect):
    if kind=="association":
        return "-." if indirect else ":"
    return "--" if indirect else "-"

used=[]
for e in s["edges"]:
    record(e);a,b=[patches[e[k]] for k in ("from","to")]

    kind=e["type"];arrow,color=styles[kind]
    if kind=="transport":
        def location(node):
            return ("interface",tuple(sorted(node["interface"]))) if "interface" in node else ("compartment",node["compartment"])
        if location(ledger[e["from"]])==location(ledger[e["to"]]):
            raise ValueError("transport endpoints need distinct location records")
    indirect=e.get("indirect",False)
    if not isinstance(indirect,bool):raise ValueError("indirect must be true or false")
    style=relation_style(kind,indirect)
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
        patch=FancyArrowPatch(u,v,patchA=a.get_bbox_patch(),patchB=b.get_bbox_patch(),arrowstyle=arrow,connectionstyle=f"arc3,rad={e.get('bend',.38 if e.get('feedback') else 0)}",color=color,linestyle=style,mutation_scale=13,linewidth=1.6,zorder=3)
        label_point=((u[0]+v[0])/2,(u[1]+v[1])/2)
    patch.set_gid(e["id"]);ax.add_patch(patch)
    evidence_level=e.get("evidence_level")
    if evidence_level is not None and evidence_level not in ("observed","inferred","unknown"):
        raise ValueError("evidence_level must be observed, inferred, or unknown")
    caption=[e["label"]] if e.get("label") else []
    if evidence_level:caption.append(evidence_level)
    if e.get("condition"):caption.append("condition: "+e["condition"])
    if caption:
        label=ax.annotate("\n".join(caption),e.get("label_xy",label_point),textcoords="offset points",xytext=(3,3),fontsize=8,color=color,bbox=dict(fc="white",ec="none",alpha=.90),zorder=5)
        label.set_gid(e["id"]+"-label")
    key=(kind,indirect)
    if key not in used:used.append(key)
# Place legend entries in a reserved band; draw the actual endpoint, not a color swatch.
legend_cols=max(1,min(len(used),len(ids)*2))
legend_rows=math.ceil(len(used)/legend_cols)
ax.set_ylim(-.27*(legend_rows+1),height)
for i,(kind,indirect) in enumerate(used):
    style=relation_style(kind,indirect)
    col=i%legend_cols;row=i//legend_cols
    x=col*len(ids)/legend_cols+.02;y=-.17-row*.27;arrow,color=styles[kind]
    glyph=FancyArrowPatch((x,y),(x+.12,y),arrowstyle=arrow,color=color,linestyle=style,mutation_scale=11)
    glyph.set_gid("edge-key-"+kind+("-indirect" if indirect else ""));ax.add_patch(glyph)
    ax.text(x+.14,y,kind+(" (indirect)" if indirect else ""),va="center",fontsize=8)
kinds=list(dict.fromkeys(n["kind"] for n in s["nodes"] if "kind" in n))
for i,k in enumerate(kinds):
    ax.text((i+.5)*len(ids)/len(kinds),-.19-legend_rows*.27,k,ha="center",va="center",fontsize=7,
            bbox=dict(boxstyle=entity_shapes[k],fc="white",ec="#526978"))
out.mkdir(exist_ok=True,parents=True)
for ext in ("svg","png","pdf"):fig.savefig(out/("figure."+ext),dpi=200)
(out/"mechanism-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2))
