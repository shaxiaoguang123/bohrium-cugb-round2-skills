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
            g=dict(title="Local demonstration");g.update({k:dict(text=t,source="p1") for k,t in [("question","Which group differs?"),("method","Measure both groups."),("result","B has a larger mean."),("conclusion","Applies to this sample.")]});g["method"]["steps"]=[dict(label="Measure",source="p1")];g["result"]["series"]=dict(csv="d.csv",category="group",value="v",ylabel="Signal (V)");Path("d.csv").write_text("group,v\nA,1\nB,3\n");dump("spec",g);run("abstract.py","spec","out")
            assert read("out/panel-map.json")["result"]["source_records"][1]==dict(csv_record=3,category="B",value=3) and "result-record-3" in Path("out/abstract.svg").read_text()
            Path("d.csv").write_text("group,v\nA,1\nA,3\n");reject("abstract.py","spec","bad")
            print("Single-page vector abstract: source-indexed result bars plus method/claim panels; duplicate summaries rejected")
        finally:
            os.chdir(previous)
