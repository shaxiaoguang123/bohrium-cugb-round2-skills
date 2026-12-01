"""Place sourced nodes in dependency order and route explicitly marked feedback."""
import argparse
import json
import subprocess
import sys
import textwrap
from graphlib import TopologicalSorter
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("graph",type=Path);p.add_argument("out",type=Path)
a=p.parse_args()
g=json.loads(a.graph.read_text())
nodes={n["id"]:n for n in g["nodes"]}
if not nodes or len(nodes)!=len(g["nodes"]):raise ValueError("need distinct node IDs")
pred={k:set() for k in nodes}
for e in g["edges"]:
    if e["from"] not in nodes or e["to"] not in nodes:raise ValueError("unknown endpoint")
    if e.get("feedback"):
        e.setdefault("bend",.38)
    else:pred[e["to"]].add(e["from"])
levels={}
for k in TopologicalSorter(pred).static_order():
    levels[k]=1+max((levels[v] for v in pred[k]),default=-1)
cols=max(levels.values())+1
layers=[[k for k in nodes if levels[k]==i] for i in range(cols)]
# Order each column by its parents' positions to reduce crossings at branch joins.
positions={}
for layer in layers:
    def parent_position(key):
        parents=pred[key]
        return sum(positions[k] for k in parents)/len(parents) if parents else .5
    layer.sort(key=parent_position)
    positions.update({k:(i+.5)/len(layer) for i,k in enumerate(layer)})
returns=[e for e in g["edges"] if e.get("feedback")]
margin=min(.28,.08+.04*len(returns)) if returns else 0.
for idx,e in enumerate(returns):
    e["return_y"]=1-margin*(idx+.5)/len(returns)
for col,layer in enumerate(layers):
    for row,k in enumerate(layer):
        n=nodes[k]
        n.update(xy=[(col+.5)/cols,(1-margin)*(1-(row+.5)/len(layer))],wh=[.72/cols,.49*(1-margin)/max(map(len,layers))])
        n["label"]="\n".join(textwrap.wrap(n["label"],width=21,break_on_hyphens=False))
g.setdefault("size",[max(6,cols*2.6),max(4,max(map(len,layers))*1.6)])
a.out.mkdir(exist_ok=True,parents=True)
spec=a.out/"placed.json"
spec.write_text(json.dumps(g,ensure_ascii=False,indent=2))
subprocess.run([sys.executable,Path(__file__).with_name("figure.py"),spec,a.out],check=True)
