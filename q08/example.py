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
            from pptx import Presentation
            p=Presentation()
            for label in ["Context","Evidence"]:
                sl=p.slides.add_slide(p.slide_layouts[0]);sl.shapes.title.text=label;sl.notes_slide.notes_text_frame.text="Interpret the calibration."
            p.save("timed.pptx");rows=[dict(page=i,seconds=30,measured_seconds=m,source="p1",takeaway="Meaning",transition="Next",requires_concepts=["offset"] if i==1 else [],introduces=["offset"] if i==2 else []) for i,m in [(1,40),(2,20)]]
            t=dict(total_seconds=70,qa_seconds=10,slides=rows,qa=[dict(page=2,question="Scope?",answer="Single study.",source="p1")]);dump("t",t);run("rehearse.py","timed.pptx","t","timed");r=read("timed/time-audit.json")
            assert r["measured_delta_including_reserved_qa"]==0 and r["overrun_pages"]==[1] and r["concept_sequence"][0]["unintroduced"]==["offset"]
            rows[1].pop("measured_seconds");dump("t",t);run("rehearse.py","timed.pptx","t","partial");assert "measured_talk_seconds" not in read("partial/time-audit.json")
            print("Compensating page overruns, prerequisites and incomplete observations identified.")
            from pptx.util import Inches
            p=Presentation();main=p.slides.add_slide(p.slide_layouts[1]);main.shapes.title.text="Sampling interval";appendix=p.slides.add_slide(p.slide_layouts[1]);appendix.shapes.title.text="Reserved Q&A"
            def button(slide,label):
                sh=slide.shapes.add_textbox(Inches(7),Inches(6),Inches(2),Inches(.35));sh.text=label;return dict(shape_id=sh.shape_id,text=label)
            nav=dict(backup_page=2,expected_title="Reserved Q&A",body_slot=1,open=button(main,"Evidence"),**{"return":button(appendix,"Return")});p.save("unlinked.pptx")
            Path("paper.txt").write_text("Samples were obtained at irregular intervals.")
            card=dict(id="interval",topic="Sampling",question="Were intervals equal?",answer="Sampling times were irregular.",limit="These observations only.",page=1,page_text="Sampling interval",source=dict(file="paper.txt",quote="irregular intervals"),navigation=nav)
            dump("card",[card]);run("qa_cards.py",".","unlinked.pptx","card","cards","--linked-deck","linked.pptx")
            p=Presentation("linked.pptx");main,backup=p.slides;assert len(p.slides)==2 and main.shapes[-1].click_action.target_slide.slide_id==backup.slide_id and backup.shapes[-1].click_action.target_slide.slide_id==main.slide_id
            assert backup.shapes.title.text==card["question"] and card["limit"] in backup.placeholders[1].text and "paper.txt" in backup.notes_slide.notes_text_frame.text
            reject("qa_cards.py",".","unlinked.pptx","card","cards","--linked-deck","locked-change.pptx","--locked","1");assert not Path("locked-change.pptx").exists()
            card["source"]["quote"]="unreported setting";dump("card",[card]);reject("qa_cards.py",".","unlinked.pptx","card","cards","--linked-deck","unverified.pptx");assert not Path("unverified.pptx").exists()
            print("Evidence-backed Q&A, editable reserved backup slide, native forward/return jumps, fixed page count, locked-page and unresolved quote rejection verified.")
            from route_example import example as route_example
            route_example(Path("audience-route"))
        finally:
            os.chdir(previous)
