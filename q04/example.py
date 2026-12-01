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
            def comp(k,x,way):return dict(id=k,label=k,source="p1",box=[x,.45,.22,.18],ports=[dict(id="pin",side="R" if way=="out" else "L",offset=.5,kind="signal",direction=way)])
            g=dict(components=[comp("Sensor",.1,"out"),comp("Meter",.65,"in")],connections=[{"id":"line","from":"Sensor.pin","to":"Meter.pin","source":"p1 pin diagram","via":[[.5,.65]]}]);dump("g",g);run("ports.py","g","out");r=read("out/ports-map.json");assert not r["review"] and len(r["connections"][0]["polyline"])==3
            g["components"][1]["ports"][0]["kind"]="energy";dump("g",g);reject("ports.py","g","bad")
            print("Named-port route and source ledger rendered; incompatible energy/signal connection rejected")
            def component(k,x,side,direction):
                return dict(id=k,label=k,box=[x,.4,.15,.2],source="drawing p2",ports=[dict(id="pin",kind="signal",side=side,direction=direction,offset=.5)])
            g=dict(components=[component("Sensor",.05,"R","out"),dict(id="Screen",label="Screen",box=[.4,.28,.2,.45],source="p2",ports=[]),component("Meter",.8,"L","in")],connections=[{"id":"link","from":"Sensor.pin","to":"Meter.pin","source":"p2","route":"orthogonal"}])
            dump("auto",g);run("ports.py","auto","routes");r=read("routes/ports-map.json");line=r["connections"][0]["polyline"]
            assert not r["review"] and len(line)>=4 and all(a[0]==b[0] or a[1]==b[1] for a,b in zip(line,line[1:]))
            g["connections"][0]["via"]=[[.5,.8]];dump("mixed",g);reject("ports.py","mixed","bad")
            print("Confirmed connection routed around central obstacle; conflicting manual route rejected.")
        finally:
            os.chdir(previous)
