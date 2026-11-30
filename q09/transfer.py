"""Rebuild mapped source objects on actual target layouts and audit coverage."""
import io,json,sys
from copy import deepcopy
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.chart import XL_CHART_TYPE
from pptx.chart.data import CategoryChartData

src,template,plan,out=map(Path,sys.argv[1:])
if out.resolve() in {src.resolve(),template.resolve()}:raise ValueError("keep both inputs")
old,new=Presentation(src),Presentation(template)
s=json.loads(plan.read_text());audit=[]
# Only remove sample slides when explicitly named by their exact current titles.
if "remove_examples" in s:
    titles=[sl.shapes.title.text if sl.shapes.title else "" for sl in new.slides]
    if s["remove_examples"]!=titles:raise ValueError("template sample inventory differs")
    for entry in list(new.slides._sldIdLst):
        new.part.drop_rel(entry.rId);new.slides._sldIdLst.remove(entry)
for row in s["pages"]:
    num=row["source_page"];layout=row["layout"]
    if not 1<=num<=len(old.slides) or not 0<=layout<len(new.slide_layouts):raise ValueError("invalid source page/layout")
    origin=old.slides[num-1];dest=new.slides.add_slide(new.slide_layouts[layout])
    shapes={sh.shape_id:sh for sh in origin.shapes}
    omitted={int(k):v for k,v in row.get("omit",{}).items()}
    mapped=[m["shape"] for m in row["map"]];slots=[m["slot"] for m in row["map"]]
    if len(set(mapped))!=len(mapped) or len(set(slots))!=len(slots) or set(mapped)&set(omitted) or any(not v for v in omitted.values()):raise ValueError("overlapping mappings or unexplained omissions")
    if set(mapped)|set(omitted)!=set(shapes):raise ValueError("every source shape needs a mapping or omission reason")
    for m in row["map"]:
        sh=shapes[m["shape"]];ph=dest.placeholders[m["slot"]]
        l,t,w,h=ph.left,ph.top,ph.width,ph.height
        if sh.has_table:
            tab=sh.table;nr,nc=len(tab.rows),len(tab.columns)
            target=dest.shapes.add_table(nr,nc,l,t,w,h).table
            for i in range(nr):
                for j in range(nc):
                    cell=tab.cell(i,j)
                    if cell.is_merge_origin:target.cell(i,j).merge(target.cell(i+cell.span_height-1,j+cell.span_width-1))
                    if not cell.is_spanned:target.cell(i,j).text=cell.text
            kind="native table"
        elif sh.has_chart:
            chart=sh.chart
            source_part=chart.part
            workbook_id=chart._chartSpace.xlsx_part_rId
            if not workbook_id or set(source_part.rels)!={workbook_id} or source_part.rels[workbook_id].is_external:
                raise ValueError("chart with external data or extra related parts requires explicit transfer")
            # Allocate a fresh destination part and workbook, then preserve source XML and data.
            stub=CategoryChartData();stub.categories=["_"];stub.add_series("_",[0])
            copied=dest.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,l,t,w,h,stub).chart
            chart_xml=copied._chartSpace;target_id=chart_xml.xlsx_part_rId
            copied.part.chart_workbook.update_from_xlsx_blob(source_part.chart_workbook.xlsx_part.blob)
            for child in list(chart_xml):chart_xml.remove(child)
            chart_xml.attrib.clear();chart_xml.attrib.update(chart._chartSpace.attrib)
            for child in chart._chartSpace:chart_xml.append(deepcopy(child))
            chart_xml.get_or_add_externalData().rId=target_id
            kind="native chart with embedded workbook"
        elif sh.shape_type==MSO_SHAPE_TYPE.PICTURE:
            if any(abs(v)>.001 for v in (sh.crop_left,sh.crop_top,sh.crop_right,sh.crop_bottom)):raise ValueError("source crop requires explicit reconciliation")
            iw,ih=sh.image.size;scale=min(w/iw,h/ih);pw,phh=int(iw*scale),int(ih*scale)
            dest.shapes.add_picture(io.BytesIO(sh.image.blob),int(l+(w-pw)/2),int(t+(h-phh)/2),pw,phh);kind="picture"
        elif sh.has_text_frame and ph.has_text_frame:
            tf=ph.text_frame;tf.clear()
            for i,para in enumerate(sh.text_frame.paragraphs):
                target=tf.paragraphs[0] if i==0 else tf.add_paragraph()
                target.text=para.text;target.level=para.level
            kind="theme text"
        else:raise ValueError("unsupported source object: "+sh.name)
        if kind!="theme text":ph._element.getparent().remove(ph._element)
        audit.append(dict(source_page=num,target_page=len(new.slides),shape=sh.shape_id,slot=m["slot"],layout=dest.slide_layout.name,kind=kind))
    if origin.has_notes_slide:dest.notes_slide.notes_text_frame.text=origin.notes_slide.notes_text_frame.text
    if omitted:audit.append(dict(source_page=num,omitted=omitted))
if len(new.slides)!=s["total"]:raise ValueError("target count differs from workorder")
new.save(out);out.with_suffix(".mapping.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
