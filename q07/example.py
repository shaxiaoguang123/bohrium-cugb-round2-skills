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
            from pptx.util import Inches
            from zipfile import ZipFile
            from io import BytesIO
            import xml.etree.ElementTree as ET
            p=Presentation();sl=p.slides.add_slide(p.slide_layouts[1]);sl.shapes.title.text="Calibration";slot=sl.placeholders[1];p.save("xy-in.pptx")
            Path("irregular.csv").write_text("t_s,voltage,group\n0,1,A\n10,4,A\n2,3,A\n3,6,B\n")
            order=dict(page=1,shape_id=slot.shape_id,expect_name=slot.name,csv="irregular.csv",mode="xy_line",xlabel="Elapsed time (s)",ylabel="Voltage (V)",series=[dict(label="A",x="t_s",y="voltage",where={"group":"A"})]);dump("xy-order",[order]);run("native_data.py","xy-in.pptx","xy-order","xy.pptx")
            chart=next(sh.chart for sh in Presentation("xy.pptx").slides[0].shapes if sh.has_chart)
            assert [float(el.text) for el in chart._chartSpace.xpath(".//c:xVal/c:numRef/c:numCache/c:pt/c:v")]==[0,2,10]
            assert [x["record"] for x in read("xy.data-map.json")[0]["xy_points"]]==[1,3,2]
            assert "Elapsed time (s)" in chart._chartSpace.xml and "Voltage (V)" in chart._chartSpace.xml
            with ZipFile(BytesIO(chart.part.chart_workbook.xlsx_part.blob)) as book:
                cells={n.get("r"):n.findtext("{*}v") for n in ET.fromstring(book.read("xl/worksheets/sheet1.xml")).iterfind(".//{*}c")}
                assert [float(cells[key]) for key in ("A2","A3","A4")]==[0,2,10]
            with open("irregular.csv","a") as f:f.write("2,8,A\n")
            reject("native_data.py","xy-in.pptx","xy-order","xy-bad.pptx")
            assert not Path("xy-bad.pptx").exists()
            print("Native numeric XY axes, irregular timing, source-row order, embedded workbook, axis units and repeated-x rejection verified.")
        finally:
            os.chdir(previous)
