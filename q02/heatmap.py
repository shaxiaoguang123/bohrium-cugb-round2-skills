"""Render a long-form measurement table as editable cells with a fixed, inspectable scale."""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, TwoSlopeNorm, to_hex
from matplotlib.patches import Patch, Rectangle

cfg, out = map(Path, sys.argv[1:])
s=json.loads(cfg.read_text())
source=cfg.parent/s["csv"]
with source.open(encoding="utf-8-sig",newline="") as stream:
    entries=[(i,r) for i,r in enumerate(csv.DictReader(stream),1)
             if all(r[k]==v for k,v in s.get("where",{}).items())]
if not entries:raise ValueError("no selected source records")
lo,hi=s["range"];centre=s.get("center")
if not all(map(math.isfinite,(lo,hi))) or lo>=hi or not s["unit"].strip():raise ValueError("declare a finite scale and unit")
if centre is not None and not lo<centre<hi:raise ValueError("centre must lie inside the scale")
norm=Normalize(lo,hi) if centre is None else TwoSlopeNorm(vcenter=centre,vmin=lo,vmax=hi)
cmap=plt.get_cmap(s.get("cmap","viridis" if centre is None else "RdBu_r"))
missing_tokens=set(s.get("missing_tokens",[""]))
values={}
for ordinal,row in entries:
    key=(row[s["row"]],row[s["column"]]);raw=row[s["value"]]
    if None in key or "" in key or raw is None or key in values:
        raise ValueError(f"ambiguous, incomplete or duplicate matrix record {ordinal}: {key}")
    value=None if raw.strip() in missing_tokens else float(raw)
    if value is not None and (not math.isfinite(value) or not lo<=value<=hi):
        raise ValueError(f"record {ordinal} cannot be represented by the declared scale")
    values[key]=(ordinal,raw,value)

def axis_order(field,order_key):
    observed=list(dict.fromkeys(r[field] for _,r in entries))
    order=s.get(order_key,observed)
    if not order or len(order)!=len(set(order)) or not set(observed)<=set(order):
        raise ValueError("axis order omits observed labels or repeats labels: "+field)
    return order

rows=axis_order(s["row"],"row_order");cols=axis_order(s["column"],"column_order")
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
fig,ax=plt.subplots(figsize=s.get("size",[max(5,len(cols)*.65+2.5),max(3,len(rows)*.45+1.8)]),layout="constrained")
ledger={};missing_styles={}
for i,r in enumerate(rows):
    for j,c in enumerate(cols):
        record,raw,v=values.get((r,c),(None,None,None));ident=f"cell-r{i+1}-c{j+1}"
        colour="#f0f0f0" if v is None else to_hex(cmap(norm(v)))
        state="absent combination" if record is None else "reported missing" if v is None else "observed"
        hatch={"absent combination":"...","reported missing":"///","observed":None}[state]
        patch=Rectangle((j-.5,i-.5),1,1,facecolor=colour,edgecolor="#999999" if v is None else "white",
                        linewidth=.6,hatch=hatch)
        ax.add_patch(patch);patch.set_gid(ident)
        if v is None:missing_styles[state]=hatch
        ledger[ident]=dict(row=r,column=c,record=record,raw=raw,value=v,colour=colour,status=state)
        if s.get("annotate") and v is not None:
            rr,gg,bb,_=cmap(norm(v));ink="white" if .21*rr+.72*gg+.07*bb<.5 else "#141414"
            ax.text(j,i,raw,ha="center",va="center",color=ink,fontsize=8).set_gid(ident+"-label")
ax.set(xlim=(-.5,len(cols)-.5),ylim=(len(rows)-.5,-.5),xlabel=s["column"],ylabel=s["row"],title=s.get("title",""))
ax.set_xticks(range(len(cols)),cols,rotation=s.get("label_angle",0));ax.set_yticks(range(len(rows)),rows)
for spine in ax.spines.values():spine.set_visible(False)
fig.colorbar(matplotlib.cm.ScalarMappable(norm=norm,cmap=cmap),ax=ax,label=s["unit"])
if missing_styles:
    handles=[Patch(facecolor="#f0f0f0",edgecolor="#999999",hatch=hatch,label=s.get("missing_labels",{}).get(state,state)) for state,hatch in missing_styles.items()]
    ax.legend(handles=handles,
              loc="upper center",bbox_to_anchor=(.5,-.20))
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("heatmap."+ext),dpi=s.get("dpi",240))
(out/"cell-map.json").write_text(json.dumps(dict(csv=s["csv"],sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    fields=[s["row"],s["column"],s["value"]],unit=s["unit"],scale=[lo,hi],center=centre,cmap=cmap.name,
    where=s.get("where",{}),cells=ledger),ensure_ascii=False,indent=2))
