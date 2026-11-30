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
        finally:
            os.chdir(previous)
