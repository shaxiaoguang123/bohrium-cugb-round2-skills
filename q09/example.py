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
            from pptx.chart.data import CategoryChartData
            from pptx.enum.chart import XL_CHART_TYPE
            p=Presentation();source=p.slides.add_slide(p.slide_layouts[5]);source.shapes.title.text="Source title";data=CategoryChartData();data.categories=["A","B"];data.add_series("Observed",[2,5]);shape=source.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(1),Inches(1),Inches(5),Inches(3),data);shape.chart.value_axis.tick_labels.number_format="0.00";shape.chart.value_axis.maximum_scale=9;shape.chart.value_axis.has_title=True;shape.chart.value_axis.axis_title.text_frame.text="Voltage (V)";source.notes_slide.notes_text_frame.text="Study p2";p.save("source.pptx")
            p=Presentation();p.slides.add_slide(p.slide_layouts[0]).shapes.title.text="Example";p.save("template.pptx")
            g=dict(total=1,remove_examples=["Example"],pages=[dict(source_page=1,layout=1,map=[dict(shape=source.shapes.title.shape_id,slot=0),dict(shape=shape.shape_id,slot=1)])]);dump("g",g);run("transfer.py","source.pptx","template.pptx","g","out.pptx")
            slide=Presentation("out.pptx").slides[0];cht=next(x.chart for x in slide.shapes if x.has_chart);assert list(cht.series[0].values)==[2.,5.] and cht.value_axis.axis_title.text_frame.text=="Voltage (V)" and "p2" in slide.notes_slide.notes_text_frame.text and slide.slide_layout.name==p.slide_layouts[1].name
            g["pages"][0]["map"].pop();dump("g",g);reject("transfer.py","source.pptx","template.pptx","g","bad.pptx")
            print("Real target layout, native chart values and axis title, notes and source-object coverage verified")
            
            assert cht.value_axis.maximum_scale==9 and cht.value_axis.tick_labels.number_format=="0.00" and cht.part.chart_workbook.xlsx_part.blob==shape.chart.part.chart_workbook.xlsx_part.blob
            from pptx import Presentation
            from pptx.util import Inches
            from PIL import Image
            p=Presentation();sl=p.slides.add_slide(p.slide_layouts[5]);sl.shapes.title.text="Signal";ph=sl.shapes.title.text_frame.paragraphs[0];run2=ph.add_run();run2.text="2";run2._r.get_or_add_rPr().set("baseline","30000");run2.font.italic=True;run2.hyperlink.address="https://example.org/source"
            Image.new("RGB",(100,70),"teal").save("crop.png");pic=sl.shapes.add_picture("crop.png",Inches(1),Inches(2),Inches(3),Inches(2));pic.crop_left=.2;pic.crop_top=.1;p.save("rich.pptx")
            Presentation().save("empty.pptx");dump("rich",dict(total=1,pages=[dict(source_page=1,layout=1,map=[dict(shape=sl.shapes.title.shape_id,slot=0),dict(shape=pic.shape_id,slot=1)])]))
            run("transfer.py","rich.pptx","empty.pptx","rich","restyled.pptx");result=Presentation("restyled.pptx").slides[0];rr=result.shapes.title.text_frame.paragraphs[0].runs[1];assert rr._r.rPr.get("baseline")=="30000" and rr.font.italic and rr.hyperlink.address=="https://example.org/source"
            rp=next(sh for sh in result.shapes if sh.shape_type==13);assert abs(rp.crop_left-.2)<1e-5 and abs(rp.crop_top-.1)<1e-5
            print("Scientific superscript, external link, emphasis and actual image crop survived transfer.")
            from pptx.oxml.xmlchemy import OxmlElement
            from pptx.oxml.ns import qn
            from pptx.opc.constants import RELATIONSHIP_TYPE as RT
            src=Presentation();first=src.slides.add_slide(src.slide_layouts[1]);first.shapes.title.text="Main";backup=src.slides.add_slide(src.slide_layouts[1]);backup.shapes.title.text="Evidence"
            first.shapes.title.click_action.target_slide=backup
            rr=backup.shapes.title.text_frame.paragraphs[0].runs[0];lk=OxmlElement("a:hlinkClick");lk.set("action","ppaction://hlinksldjump");lk.set(qn("r:id"),backup.part.relate_to(first.part,RT.SLIDE));rr._r.get_or_add_rPr().append(lk);src.save("linked-source.pptx")
            tpl=Presentation();tpl.slides.add_slide(tpl.slide_layouts[0]).shapes.title.text="Retained template";tpl.save("link-template.pptx")
            def mapped(page,slide):
                return dict(source_page=page,layout=1,map=[dict(shape=sh.shape_id,slot=sh.placeholder_format.idx) for sh in slide.placeholders])
            plan=dict(total=3,pages=[mapped(2,backup),mapped(1,first)]);dump("links-plan",plan);run("transfer.py","linked-source.pptx","link-template.pptx","links-plan","reordered.pptx")
            keep,evidence,main=Presentation("reordered.pptx").slides;assert keep.shapes.title.text=="Retained template" and main.shapes.title.click_action.target_slide.slide_id==evidence.slide_id
            runlink=evidence.shapes.title.text_frame.paragraphs[0].runs[0]._r.rPr.find(qn("a:hlinkClick"));assert evidence.part.related_part(runlink.get(qn("r:id"))).slide.slide_id==main.slide_id and len([i for i in read("reordered.mapping.json") if i["kind"]=="internal slide jump"])==2
            plan["pages"].pop();plan["total"]=2;dump("dangling",plan);reject("transfer.py","linked-source.pptx","link-template.pptx","dangling","dangling.pptx");assert not Path("dangling.pptx").exists()
            print("Native shape and run slide jumps survive source reordering and retained template cover; dangling targets rejected.")
        finally:
            os.chdir(previous)
