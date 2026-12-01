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
            from hashlib import sha256
            pdf=fitz.open();pg=pdf.new_page(width=320,height=220)
            pg.draw_rect(fitz.Rect(20,40,140,110),color=None,fill=(0,0,1));pg.insert_text((23,128),"Fig. 1. Reference.")
            pg.draw_rect(fitz.Rect(176,40,296,110),color=None,fill=(1,0,0));pg.insert_text((178,128),"Fig. 10. Result.")
            pdf.save("panels.pdf");pdf.close()
            ref={"page":1,"quote":"Fig. 1. Reference.","crop":[20,40,140,110],"place":{"x":1,"y":2,"width":4},"caption":"Fig. 1. Reference.","caption_anchor":{"box":[20,113,145,138],"text":"Fig. 1. Reference."}}
            g["slides"][0]["evidence"]=[ref];dump("nearby",g);run("paper_assets.py","panels.pdf","nearby","bound")
            run("slides.py","withcover.pptx","bound/deck-plan.json","bound.pptx")
            asset=read("bound/paper-map.json")[0]["evidence"][0];loc=read("bound.picture-map.json")[0]
            sh={sh.shape_id:sh for sh in Presentation("bound.pptx").slides[loc["page"]-1].shapes}
            assert loc["evidence_id"]==asset["evidence_id"] and sha256(sh[loc["picture_shape"]].image.blob).hexdigest()==asset["asset_sha256"] and sh[loc["caption_shape"]].text==ref["caption"]
            assert 0<=asset["verified_caption"]["gap_pt"]<=36
            ref["crop"]=[176,40,296,110];dump("wrong-panel",g);reject("paper_assets.py","panels.pdf","wrong-panel","wrong-panel-out")
            ref["caption_anchor"]={"box":[176,113,310,138],"text":"Fig. 1"};dump("near-number",g);reject("paper_assets.py","panels.pdf","near-number","near-number-out")
            with fitz.open("panels.pdf") as source:
                source[0].set_rotation(90);matrix=source[0].rotation_matrix;source.save("side.pdf")
            ref["crop"]=list(fitz.Rect(20,40,140,110)*matrix)
            ref["caption_anchor"]={"box":list(fitz.Rect(20,113,145,138)*matrix),"text":"Fig. 1. Reference.","axis":"horizontal"}
            dump("side",g);run("paper_assets.py","side.pdf","side","side-out");assert read("side-out/paper-map.json")[0]["evidence"][0]["verified_caption"]["axis"]=="horizontal"
            print("Panel-local source caption and actual saved picture/caption IDs verified; wrong same-page panel and partial figure number rejected.")
        finally:
            os.chdir(previous)
