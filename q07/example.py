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
            from pptx.util import Inches
            prs=Presentation();sl=prs.slides.add_slide(prs.slide_layouts[5]);t=sl.shapes.add_table(1,1,Inches(1),Inches(1),Inches(4),Inches(1));para=t.table.cell(0,0).text_frame.paragraphs[0];para.add_run().text="Dose: 1";rr=para.add_run();rr.text="2 mg; stable";rr.font.bold=True;prs.slides.add_slide(prs.slide_layouts[5]).shapes.title.text="Protected";prs.save("in.pptx")
            e=dict(page=1,shape_id=t.shape_id,cell=[0,0],paragraph=0,old="12 mg",new="10 mg",reason="local data correction");dump("plan",[e]);run("patch_deck.py","in.pptx","plan","out.pptx")
            q=Presentation("out.pptx");cell=q.slides[0].shapes[-1].table.cell(0,0);assert cell.text=="Dose: 10 mg; stable" and cell.text_frame.paragraphs[0].runs[-1].font.bold and q.slides[1].shapes.title.text=="Protected" and read("out.changes.json")[0]["affected_runs"]==2
            reject("patch_deck.py","out.pptx","plan","bad.pptx")
            print("Cross-run native table edit, suffix styling and protected slide preserved; stale workorder rejected")
            from pptx import Presentation
            p=Presentation();sl=p.slides.add_slide(p.slide_layouts[0]);sl.shapes.title.text="12 mV";sl.notes_slide.notes_text_frame.text="Observed 12 mV.";p.save("sync.pptx")
            base=dict(page=1,paragraph=0,old="12 mV",new="10 mV",reason="source table correction",sync_group="amplitude",required_surfaces=["caption","notes"])
            ops=[dict(base,surface_id="caption",shape_id=sl.shapes.title.shape_id),dict(base,surface_id="notes",target="notes")];dump("sync",ops);run("patch_deck.py","sync.pptx","sync","fixed.pptx");pg=Presentation("fixed.pptx").slides[0];assert pg.shapes.title.text=="10 mV" and pg.notes_slide.notes_text_frame.text=="Observed 10 mV."
            dump("missing",ops[:1]);reject("patch_deck.py","sync.pptx","missing","incomplete.pptx");assert not Path("incomplete.pptx").exists()
            print("Atomic notes and caption change verified; missing required surface produced no output deck.")
        finally:
            os.chdir(previous)
