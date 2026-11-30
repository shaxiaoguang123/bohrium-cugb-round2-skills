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
for col,layer in enumerate(layers):
    for row,k in enumerate(layer):
        n=nodes[k]
        n.update(xy=[(col+.5)/cols,1-(row+.5)/len(layer)],wh=[.72/cols,.49/max(map(len,layers))])
        n["label"]="\n".join(textwrap.wrap(n["label"],width=21,break_on_hyphens=False))
g.setdefault("size",[max(6,cols*2.6),max(4,max(map(len,layers))*1.6)])
a.out.mkdir(exist_ok=True,parents=True)
spec=a.out/"placed.json"
spec.write_text(json.dumps(g,ensure_ascii=False,indent=2))
subprocess.run([sys.executable,Path(__file__).with_name("figure.py"),spec,a.out],check=True)
