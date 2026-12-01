"""Generate an editable technical route with an audited input/output ledger."""
import json
import sys
import textwrap
from graphlib import TopologicalSorter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

cfg, out = map(Path, sys.argv[1:])
spec = json.loads(cfg.read_text())
stages = {}
for stage in spec["stages"]:
    key = stage["id"]
    if key in stages or not key or not stage["source"].strip() or not stage["label"].strip():
        raise ValueError("stage needs a unique ID, label and source")
    for field in ("inputs", "outputs"):
        items = stage[field]
        if not isinstance(items, list) or len(items) != len(set(items)) or any(not x.strip() for x in items):
            raise ValueError(f"invalid {field} at {key}")
    stages[key] = stage
if not stages:
    raise ValueError("empty route")

external = spec.get("external_inputs", {})
if any(not origin.strip() for origin in external.values()):
    raise ValueError("external inputs need source locators")
parents = {key: set() for key in stages}
received = {key: set() for key in stages}
ids = set(stages)
feedback = []
for link in spec["links"]:
    key, origin, target = link["id"], link["from"], link["to"]
    if key in ids or not link["source"].strip() or origin not in stages or target not in stages:
        raise ValueError("invalid or unsourced route link: " + key)
    ids.add(key)
    if link.get("repeat"):
        if not link.get("condition","").strip():
            raise ValueError("repeat path needs a source-backed condition")
        feedback.append(key)
        continue
    delivered = link["artifact"]
    if delivered not in stages[origin]["outputs"] or delivered not in stages[target]["inputs"]:
        raise ValueError("unmatched deliverable on " + key)
    parents[target].add(origin)
    received[target].add(delivered)
rank = {}
for key in TopologicalSorter(parents).static_order():
    missing = set(stages[key]["inputs"]) - received[key] - external.keys()
    if missing:
        raise ValueError(f"{key} lacks a producer/source for {sorted(missing)}")
    rank[key] = 1 + max((rank[n] for n in parents[key]), default=-1)

# Returning to an unrelated or later branch is not a repeat of this route.
ancestors = {}
for stage in rank:
    ancestors[stage] = set(parents[stage])
    for parent in parents[stage]:
        ancestors[stage].update(ancestors[parent])
for link in spec["links"]:
    if link.get("repeat") and link["to"]!=link["from"] and link["to"] not in ancestors[link["from"]]:
        raise ValueError("repeat must point to the current stage or an earlier prerequisite: "+link["id"])

levels = [[key for key in stages if rank[key] == n] for n in range(max(rank.values()) + 1)]
depth = max(map(len,levels))
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":spec.get("font","DejaVu Sans")})
fig, ax = plt.subplots(figsize=spec.get("size",[max(6, 3*len(levels)),max(3,depth*2+len(feedback)*.65)]),layout="constrained")
ax.set(xlim=(-.55,len(levels)-.45),ylim=(-.6,depth-.35+.44*len(feedback)));ax.axis("off")
artists = {}
for n, keys in enumerate(levels):
    for row,key in enumerate(keys):
        stage=stages[key]
        at=(n,(depth-1)/2+(len(keys)-1)/2-row)
        milestone=bool(stage.get("milestone"))
        label=textwrap.fill(stage["label"],19)
        artist=ax.text(*at,label,ha="center",va="center",fontsize=10,zorder=3,
                       bbox=dict(boxstyle="round,pad=.6",fc="#dae9e4" if milestone else "#edf2f6",
                                 ec="#315662",lw=2 if milestone else 1))
        artist.set_gid(key);artists[key]=artist
fig.canvas.draw()
for link in spec["links"]:
    key=link["id"];a,b=artists[link["from"]],artists[link["to"]]
    x,y=a.get_position();xx,yy=b.get_position()
    condition=link.get("condition","")
    if link.get("repeat"):
        from matplotlib.path import Path as MplPath
        inverse=ax.transData.inverted()
        top_a=a.get_bbox_patch().get_window_extent().transformed(inverse).y1
        top_b=b.get_bbox_patch().get_window_extent().transformed(inverse).y1
        lane=depth-.28+.44*feedback.index(key)
        if x==xx:
            path=[(x+.04,top_a),(x+.04,lane),(xx-.16,lane),(xx-.16,top_b)]
        else:
            path=[(x,top_a),(x,lane),(xx,lane),(xx,top_b)]
        arrow=FancyArrowPatch(path=MplPath(path),arrowstyle="-|>",linestyle="--",color="#874940",mutation_scale=12)
        label_at=((x+xx)/2,lane);label=condition
    else:
        arrow=FancyArrowPatch((x,y),(xx,yy),patchA=a.get_bbox_patch(),patchB=b.get_bbox_patch(),
                              arrowstyle="-|>",color="#34546b",mutation_scale=12)
        label_at=((x+xx)/2,(y+yy)/2);label=link["artifact"]+(" · "+condition if condition else "")
    arrow.set_gid(key);ax.add_patch(arrow)
    ax.annotate(label,label_at,xytext=(0,4),textcoords="offset points",ha="center",fontsize=8,
                bbox=dict(fc="white",ec="none",alpha=.9,pad=.6)).set_gid(key+"-label")
ax.set_title(spec.get("title",""))
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):
    fig.savefig(out/("route."+ext),dpi=spec.get("dpi",220))
(out/"stage-map.json").write_text(json.dumps(dict(stages=list(stages.values()),links=spec["links"],external_inputs=external,
    levels=levels,feedback_ids=feedback,milestones=[k for k,v in stages.items() if v.get("milestone")]),ensure_ascii=False,indent=2))
