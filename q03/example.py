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
            Path("measures.csv").write_text("id,v,cond\nA,0,baseline\nB,1.4,baseline\nB,2.0,other\n")
            g=dict(compartments=[dict(id="zone",label="Compartment",source="p1")],nodes=[dict(id=k,label=k,measurement_key=k,compartment="zone",source="p1") for k in ["A","B","C"]],edges=[],measurement=dict(csv="measures.csv",key="id",value="v",unit="ratio",condition="Baseline",range=[0,2],where={"cond":"baseline"}))
            dump("quant",g);run("compartments.py","quant","quant-out");ledger=read("quant-out/mechanism-map.json")
            assert ledger["A"]["measurement_source"]["value"]==0 and ledger["C"]["measurement_source"]["status"]=="unreported" and ledger["A"]["fill"]!=ledger["C"]["fill"] and ledger["B"]["measurement_source"]["record"]==2
            g["measurement"].pop("where");dump("ambiguous",g);reject("compartments.py","ambiguous","bad")
            print("Scoped table join, shared colour scale, zero versus unreported, and duplicate-key rejection verified.")
            from xml.etree import ElementTree as ET
            zones=[dict(id=k,label=k,source="synthetic location record") for k in ("outside","cytosol","nucleus")]
            nodes=[dict(id="surface",label="Interface component",interface=["outside","cytosol"],source="interface record"),dict(id="inner",label="Readout",compartment="cytosol",source="cytosol record")]
            g=dict(compartments=zones,nodes=nodes,edges=[{"id":"link","from":"surface","to":"inner","type":"association","source":"example location diagram"}])
            dump("mem",g);run("compartments.py","mem","spatial");ledger=read("spatial/mechanism-map.json")
            assert ledger["surface"]["drawn_position"][0]==1 and ledger["inner"]["drawn_position"][0]==1.5
            svg=ET.parse("spatial/figure.svg");assert svg.find(".//*[@id='boundary-1']") is not None and svg.find(".//*[@id='surface']") is not None
            nodes[0]["interface"]=["outside","nucleus"];dump("distant",g);reject("compartments.py","distant","bad")
            print("Sourced interface component anchored on the shared membrane; non-adjacent interface rejected.")
        finally:
            os.chdir(previous)
