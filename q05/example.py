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
            c=dict(csv="groups.csv",category="arm",value="mean",ylabel="Signal (mV)",
                   interval=dict(lower="lo",upper="hi",kind="95% CI"),
                   contrast=dict(reference="R",target="T",unit="mV",relative=True,decimals=1))
            g["result"]=dict(text="{contrast}",source="synthetic summary, rows R and T",series=c)
            Path("groups.csv").write_text("arm,mean,lo,hi\nT,5,4,7.5\nR,8,7.5,9\n")
            dump("compare",g);run("abstract.py","compare","cmp");result=read("cmp/panel-map.json")["result"]
            audit=result["contrast_audit"];assert audit["records"]==[3,2] and audit["target_minus_reference"]=="-3" and audit["relative_percent"]=="-37.500"
            assert "-37.5%" in result["text"] and result["uncertainty"]["records"][0]==dict(csv_record=2,lower=4,upper=7.5)
            assert "{contrast}" not in Path("cmp/abstract.svg").read_text()
            Path("groups.csv").write_text("arm,mean,lo,hi\nT,5,6,7\nR,8,7,9\n");reject("abstract.py","compare","bad-interval")
            Path("groups.csv").write_text("arm,mean,lo,hi\nT,5,4,7\nR,0,0,1\n");reject("abstract.py","compare","bad-reference")
            c["contrast"]["unit"]="%";c["ylabel"]="Proportion (%)";g["result"]["series"]=c
            Path("groups.csv").write_text("arm,mean,lo,hi\nR,12,11,13\nT,15,14,16\n")
            dump("percent",g);run("abstract.py","percent","rate")
            label=read("rate/panel-map.json")["result"]["contrast_audit"]["visible_label"]
            assert "+3.0 pp" in label and "+25.0%" in label
            print("The visible contrast tracks reversed source rows, asymmetric limits and units; invalid source intervals and undefined relative change rejected.")
        finally:
            os.chdir(previous)
