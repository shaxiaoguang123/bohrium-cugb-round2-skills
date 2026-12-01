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
            import fitz
            from pptx import Presentation
            pdf=fitz.open();p=pdf.new_page();p.insert_text((50,90),"Fig. 1. Measured response.");p.draw_rect(fitz.Rect(50,120,220,170));pdf.save("paper.pdf")
            Presentation().save("template.pptx");ref=dict(page=1,quote="Measured response.",crop=[45,70,225,180],place=dict(x=1,y=2,width=4))
            g=dict(total=1,slides=[dict(role="result",claim="Measured response.",layout=1,slots={"0":"Observed response"},notes="Read the source figure.",evidence=[ref])]);dump("g",g);run("paper_assets.py","paper.pdf","g","out");run("slides.py","template.pptx","out/deck-plan.json","presentation.pptx")
            q=Presentation("presentation.pptx");assert len(q.slides[0].shapes)>2 and read("out/paper-map.json")[0]["evidence"][0]["asset"].endswith(".png")
            ref["quote"]="Missing quote";dump("g",g);reject("paper_assets.py","paper.pdf","g","bad")
            print("Actual PDF crop, excerpt anchor, native slide placement and absent quote rejection verified")
            import fitz
            from PIL import Image
            from pptx import Presentation
            pdf=fitz.open();pg=pdf.new_page(width=250,height=180);pg.insert_text((20,20),"Measured signal");pg.draw_rect(fitz.Rect(40,80,110,130),color=None,fill=(1,0,0));pg.set_rotation(90);crop=list(fitz.Rect(45,85,105,125)*pg.rotation_matrix);pdf.save("rotated.pdf");pdf.close()
            p=Presentation();p.slides.add_slide(p.slide_layouts[0]).shapes.title.text="Retained cover";p.save("withcover.pptx")
            ref=dict(page=1,quote="Measured signal",crop=crop,place=dict(x=1,y=2,width=4,height=2),caption="Fig. 1 · measured region")
            g=dict(total=2,slides=[dict(role="result",claim="Shown region",layout=1,slots={"0":"Result"},notes="Condition A.",evidence=[ref])]);dump("rotate",g)
            run("paper_assets.py","rotated.pdf","rotate","rot");mapped=read("rot/paper-map.json")[0];assert mapped["slide"]==2 and mapped["evidence"][0]["page_rotation"]==90
            im=Image.open(Path("rot")/mapped["evidence"][0]["asset"]).convert("RGB");assert im.getpixel((im.width//2,im.height//2))[0]>230 and im.getpixel((im.width//2,im.height//2))[1]<40
            run("slides.py","withcover.pptx","rot/deck-plan.json","rotated.pptx");pg=Presentation("rotated.pptx").slides[1];assert any(s.has_text_frame and "Fig. 1" in s.text for s in pg.shapes)
            print("Rotated PDF crop verified by pixel colour; retained-cover page numbering and editable figure caption verified.")
        finally:
            os.chdir(previous)
