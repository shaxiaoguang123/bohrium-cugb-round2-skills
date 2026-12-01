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
            g=dict(title="Calibration",size_mm=[210,120],body_pt=11)
            for key,copy in [("question","How stable is the reading?"),("method","Compare paired observations."),("result","Signal increased by 3 mV."),("conclusion","Applies to the observed range.")]:g[key]=dict(text=copy,source="local observations")
            dump("print",g);run("abstract.py","print","print-out");r=read("print-out/print-check.json");assert r["size_mm"]==[210.,120.] and not r["review_panels"] and "result-claim" in Path("print-out/abstract.svg").read_text()
            g["result"]["text"]="Very long source-qualified heading. "*80;dump("crowded",g);reject("abstract.py","crowded","overflow");assert "result" in read("overflow/print-check.json")["review_panels"]
            print("Requested physical size, editable claim IDs and actual print overflow detection verified.")
        finally:
            os.chdir(previous)
