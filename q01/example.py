"""Run the independent synthetic example in a temporary directory."""
import json,os,subprocess,sys,tempfile
from pathlib import Path

skill=Path(__file__).resolve().parent
def dump(path,value):Path(path).write_text(json.dumps(value))
def read(path):return json.loads(Path(path).read_text())
def run(script,*args):subprocess.run([sys.executable,"-B",skill/script,*args],check=True)
def reject(script,*args):
    result=subprocess.run([sys.executable,"-B",skill/script,*args],capture_output=True)
    if result.returncode==0:raise AssertionError("invalid input accepted")

if __name__=="__main__":
    previous=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            d={"nodes":[dict(id=k,label=k,source=k) for k in "ABCD"],"edges":[{"id":str(i),"from":u,"to":v,"type":"flow","source":"p1"} for i,(u,v) in enumerate(["AB","AC","BD","CD"])]};d["edges"].append({"id":"return","from":"D","to":"A","type":"flow","source":"p2","feedback":True})
            dump("g",d);run("layers.py","g","out");g=read("out/placed.json");pos={n["id"]:n["xy"] for n in g["nodes"]}
            assert pos["B"][0]==pos["C"][0] and pos["B"][1]!=pos["C"][1] and pos["D"][0]>pos["A"][0]
            assert len(read("out/evidence.json"))==9
            del d["edges"][-1]["feedback"];dump("g",d);reject("layers.py","g","bad")
            print("Branch, join, sourced feedback rendered; unmarked cycle rejected")
            d=dict(nodes=[dict(id=k,label=k,source="Fig A") for k in ["Input","Control","Measure"]], edges=[{"id":"e1","from":"Input","to":"Control","type":"flow","source":"p1"},{"id":"e2","from":"Control","to":"Measure","type":"flow","source":"p2"},{"id":"fb","from":"Measure","to":"Control","feedback":True,"label":"repeat","type":"flow","source":"p3"}])
            dump("g",d);run("layers.py","g","out");placed=read("out/placed.json")
            assert placed["edges"][-1]["return_y"]>max(n["xy"][1]+n["wh"][1]/2 for n in placed["nodes"])
            dump("topology",dict(objects=d["nodes"],edges=d["edges"]));run("relations.py","out/figure.svg","topology","topology-log")
            assert not read("topology-log")["issues"] and "fb-label" in Path("out/figure.svg").read_text()
            print("Feedback lane clears nodes; generated labels can be audited directly.")
            Path("curve.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><defs><marker id="tip" markerWidth="6" markerHeight="6" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6Z"/></marker></defs><g transform="translate(10 10) scale(2)"><rect id="left" x="0" y="5" width="10" height="10"/><rect id="right" x="60" y="5" width="10" height="10"/><path id="curve" d="M10 10 Q30 -5 60 10" style="fill:none;stroke:black;marker-end:url(#tip)"/></g></svg>')
            edge={"id":"curve","from":{"id":"left","anchor":[1,.5]},"to":{"id":"right","anchor":[0,.5]},"marker":"tip","tolerance":.1,"source":"synthetic drawing order"}
            dump("ports",[edge]);run("ports_audit.py","curve.svg","ports","geometry")
            r=read("geometry")[0];assert max(abs(v-w) for p,q in zip(r["ends"],[[30,30],[130,30]]) for v,w in zip(p,q))<.01 and max(r["distances"])<.1
            Path("flipped.svg").write_text(Path("curve.svg").read_text().replace("marker-end","marker-start"))
            reject("ports_audit.py","flipped.svg","ports","backward");assert min(read("backward")[0]["distances"])>99
            print("Root-space transformed curve endpoints measured; reversed CSS arrow rejected.")
        finally:
            os.chdir(previous)
