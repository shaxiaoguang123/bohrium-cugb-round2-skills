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
            d=dict(compartments=[dict(id=x,label=x,source="example p1") for x in ("left","right")],nodes=[dict(id=k,label=k,source="p1",compartment=z) for k,z in [("A","left"),("B","right"),("C","right")]],edges=[{"id":"move","from":"A","to":"B","type":"transport","source":"p1"},{"id":"limit","from":"B","to":"C","type":"inhibition","indirect":True,"source":"p2"}])
            dump("g",d);run("compartments.py","g","out");assert read("out/mechanism-map.json")["limit"]["indirect"] and "inhibition (indirect)" in Path("out/figure.svg").read_text()
            d["nodes"][1]["compartment"]="left";dump("g",d);reject("compartments.py","g","bad")
            print("Compartment-aware transport, inhibitory endpoint and indirect legend rendered; location mismatch rejected")
        finally:
            os.chdir(previous)
