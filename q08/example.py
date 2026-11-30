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
            from pptx import Presentation
            p=Presentation();p.slides.add_slide(p.slide_layouts[0]).shapes.title.text="Question";p.save("deck.pptx")
            def cue(k,sec,required=False,**kw):return dict(id=k,seconds=sec,required=required,source="p1",text=k,**kw)
            cfg=dict(audience="general",total_seconds=55,qa_seconds=15,qa=[dict(page=1,question="Scope?",answer="Sample only",source="p1")],pages=[dict(title="Question",takeaway="Scope",cues=[cue("core",20,True),cue("definition",5),cue("example",15,audiences=["general"],requires=["definition"]),cue("detail",15,audiences=["expert"])])]);dump("c",cfg);run("adapt_talk.py","deck.pptx","c","out");r=read("out/choices.json");assert r["used"]==40 and {c["id"] for c in r["cues"] if c["included"]}=={"core","definition","example"}
            run("rehearse.py","out/talk.pptx","out/timing.json","rehearsal");assert not read("rehearsal/time-audit.json")["review"];cfg["total_seconds"]=25;dump("c",cfg);reject("adapt_talk.py","deck.pptx","c","bad")
            print("Audience-specific notes with prerequisites, reserved Q&A, exact timing and mandatory-overrun rejection verified")
        finally:
            os.chdir(previous)
