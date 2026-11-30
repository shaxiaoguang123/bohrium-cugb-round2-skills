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
            Path("raw.csv").write_text("g,id,v\nA,a,2\nA,b,6\nB,x,4\n");dump("spec",dict(csv="raw.csv",group="g",unit_id="id",value="v",ylabel="Signal (V)",error="SEM"));run("replicates.py","spec","out")
            a,b=read("out/series-map.json")["groups"];assert a["mean"]==4 and abs(a["error"]-2)<1e-8 and b["error"] is None and a["rows"][1]["record"]==3
            assert "source-record-2" in Path("out/figure.svg").read_text()
            with open("raw.csv","a") as f:f.write("A,b,5\n")
            reject("replicates.py","spec","bad")
            print("Actual raw-point plot, SEM, singleton and repeated-unit rejection verified")
        finally:
            os.chdir(previous)
