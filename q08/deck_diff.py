"""Compare editable-object content, notes, data and layout changes across native decks."""
import argparse,hashlib,json
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
def sha(data):return hashlib.sha256(data).hexdigest()
def inventory(page):
    result={}
    def collect(shapes,parent=""):
        for sh in shapes:
            key=parent+str(sh.shape_id)
            row=dict(name=sh.name,geometry=[sh.left,sh.top,sh.width,sh.height],xml=sha(sh._element.xml.encode()))
            if sh.has_text_frame:row["text"]=sh.text
            if sh.has_table:row["cells"]=[[c.text for c in r.cells] for r in sh.table.rows]
            if sh.has_chart:
                row["chart"]=sha(sh.chart.part.blob)
                book=sh.chart.part.chart_workbook.xlsx_part
                if book:row["workbook"]=sha(book.blob)
            if sh.shape_type==MSO_SHAPE_TYPE.PICTURE:row["image"]=sha(sh.image.blob)
            result[key]=row
            if hasattr(sh,"shapes"):collect(sh.shapes,key+"/")
    collect(page.shapes)
    result["@layout"]=dict(name=page.slide_layout.name,master=str(page.slide_layout.slide_master.part.partname),layout_hash=sha(page.slide_layout.part.blob))
    result["@notes"]=dict(text=page.notes_slide.notes_text_frame.text if page.has_notes_slide and page.notes_slide.notes_text_frame else "")
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("before",type=Path);p.add_argument("after",type=Path);p.add_argument("out",type=Path);p.add_argument("--locked",type=int,nargs="*",default=[]);a=p.parse_args()
    before,after=Presentation(a.before),Presentation(a.after);changes=[]
    for i in range(max(len(before.slides),len(after.slides))):
        old=inventory(before.slides[i]) if i<len(before.slides) else {}
        new=inventory(after.slides[i]) if i<len(after.slides) else {}
        for obj in sorted(old.keys()|new.keys()):
            v,w=old.get(obj,{}),new.get(obj,{})
            diff={k:{"before":v.get(k),"after":w.get(k)} for k in v.keys()|w.keys() if v.get(k)!=w.get(k)}
            if diff:changes.append(dict(page=i+1,object=obj,changed=diff))
    blocked=sorted({e["page"] for e in changes}&set(a.locked))
    a.out.write_text(json.dumps(dict(changes=changes,locked_changed=blocked),ensure_ascii=False,indent=2))
    if blocked:raise SystemExit("locked content changed")
if __name__=="__main__":main()
