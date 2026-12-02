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
            Path("limits.csv").write_text("x,series,y,lo,hi\n1,A,4,2,9\n2,A,7,6,11\n")
            panel=dict(kind="line",title="Measured signal",x="x",y="y",interval=["lo","hi"],error_kind="95% CI",xlabel="Time (s)",ylabel="Response",yscale="log")
            spec=dict(csv="limits.csv",series="series",panels=[panel]);dump("ci",spec);run("panels.py","ci","ci-out")
            pt=read("ci-out/point-map.json")["p1-record1"];assert (pt["lower"],pt["upper"],pt["y"],pt["scale"])==(2,9,4,"log")
            Path("limits.csv").write_text("x,series,y,lo,hi\n1,A,4,0,9\n");reject("panels.py","ci","ci-bad")
            print("Asymmetric intervals retain both source endpoints; zero lower limit on log axis rejected.")
            Path("signal.csv").write_text("group,t,mV\nA,7,2\nA,0,0\nA,1,1\nA,4,3\n")
            Path("plan.csv").write_text("group,t\nA,0\nA,1\nA,2\nA,4\nA,7\n")
            trace_panel=dict(kind="line",title="Signal",x="t",y="mV",xlabel="Time (s)",ylabel="Voltage (mV)",
                             sampling={"schedule":{"csv":"plan.csv","series":"group","x":"t"}})
            dump("sampling",dict(csv="signal.csv",series="group",panels=[trace_panel]))
            run("panels.py","sampling","sampled")
            traced=read("sampled/line-map.json")["p1"]
            assert [v["x"] for v in traced["series"]["A"]["segments"]]==[[0,1],[4,7]]
            assert traced["missing_marks"][0]["plan_record"]==3 and traced["missing_marks"][0]["record"] is None
            with Path("signal.csv").open("a") as handle:handle.write("A,6,1\n")
            reject("panels.py","sampling","unplanned")
            print("Source schedule breaks a missed sample; long valid interval and measured zero retained.")
            from xml.etree import ElementTree as ET
            Path("matrix.csv").write_text("sample,condition,delta\nA,cold,0\nA,warm,NA\nB,cold,-2\n")
            hm=dict(csv="matrix.csv",row="sample",column="condition",value="delta",unit="Change (V)",range=[-2,4],center=0,missing_tokens=["NA"],annotate=True)
            dump("hm",hm);run("heatmap.py","hm","heat")
            cells=read("heat/cell-map.json")["cells"];zero=cells["cell-r1-c1"];na=cells["cell-r1-c2"];absent=cells["cell-r2-c2"]
            assert zero["value"]==0 and zero["colour"]!=na["colour"] and na["record"]==2 and na["status"]=="reported missing"
            assert absent["record"] is None and absent["status"]=="absent combination"
            svg=ET.parse("heat/heatmap.svg");assert all(svg.find(".//*[@id='"+k+"']") is not None for k in cells)
            with Path("matrix.csv").open("a") as f:f.write("B,cold,3\n")
            reject("heatmap.py","hm","dup")
            print("Editable heatmap cells retain source records; zero, NA and absent combination distinguished; duplicates rejected.")
        finally:
            os.chdir(previous)
