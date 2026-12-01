"""Rebuild mapped source objects on actual target layouts and audit coverage."""
import io,json,sys
from copy import deepcopy
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.chart import XL_CHART_TYPE
from pptx.chart.data import CategoryChartData
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

pending_links=[]
def copy_link(link,source_part,target_parent,target_part):
    rid=link.get(qn("r:id"))
    if not rid:raise ValueError("relative slide actions require explicit reconciliation")
    rel=source_part.rels[rid];action=link.get("action")
    copied=deepcopy(link);target_parent.append(copied)
    if not action and rel.is_external and rel.reltype==RT.HYPERLINK:
        copied.set(qn("r:id"),target_part.relate_to(rel.target_ref,RT.HYPERLINK,is_external=True))
    elif action=="ppaction://hlinksldjump" and rel.reltype==RT.SLIDE and not rel.is_external:
        # Destination pages can occur later in the plan, or in a different order.
        pending_links.append((copied,target_part,rel.target_part.partname))
    else:raise ValueError("unsupported action/link; specify a manual mapping")

def copy_scientific_text(source,target):
    """Keep scientific inline semantics while inheriting the destination typography."""
    target.clear()
    for i,para in enumerate(source.paragraphs):
        dest=target.paragraphs[0] if i==0 else target.add_paragraph()
        dest.level=para.level
        for child in para._p:
            if child.tag==qn("a:br"):
                dest.add_line_break();continue
            if child.tag in (qn("a:pPr"),qn("a:endParaRPr")):continue
            if child.tag!=qn("a:r"):raise ValueError("source has a field or inline object; reconcile explicitly")
            run=dest.add_run();run.text=child.findtext(qn("a:t")) or ""
            prop=child.find(qn("a:rPr"))
            if prop is None:continue
            newprop=run._r.get_or_add_rPr()
            for k in ("baseline","b","i","u","strike","lang","altLang"):
                if prop.get(k) is not None:newprop.set(k,prop.get(k))
            for lk in prop:
                if lk.tag==qn("a:hlinkClick"):
                    copy_link(lk,source.part,newprop,target.part)
                if lk.tag==qn("a:hlinkMouseOver"):raise ValueError("hover link requires explicit mapping")

def fit_group(shape, slide, bounds):
    """Keep group-local coordinates, child editing and connector anchors together."""
    if shape.rotation or min(shape.width,shape.height)<=0:
        raise ValueError("rotate or repair the outer group before mapping")
    el=deepcopy(shape._element)
    if el.xpath(".//p:graphicFrame | .//p:oleObj | .//p:contentPart | .//p:ph"):
        raise ValueError("group contains a graphic frame, placeholder or external content; map those parts explicitly")
    ids=[int(n.get("id")) for n in slide.shapes._spTree.xpath(".//p:cNvPr")]
    next_id=max(ids,default=0)+1
    id_map={}
    for n in el.xpath(".//p:cNvPr"):
        old_id=n.get("id")
        if old_id in id_map:raise ValueError("duplicate shape ID in source group")
        id_map[old_id]=str(next_id);n.set("id",str(next_id));next_id+=1
    for n in el.xpath(".//a:stCxn | .//a:endCxn"):
        if n.get("id") not in id_map:raise ValueError("connector crosses group boundary; explicitly map linked objects")
        n.set("id",id_map[n.get("id")])
    for n in el.iter():
        for attribute,rid in list(n.attrib.items()):
            if not attribute.startswith("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"):continue
            if n.tag!=qn("a:blip") or attribute!=qn("r:embed"):raise ValueError("unsupported relationship inside group; map explicitly")
            rel=shape.part.rels[rid]
            if rel.is_external or rel.reltype!=RT.IMAGE:raise ValueError("group image is externally linked")
            _,new_id=slide.part.get_or_add_image_part(io.BytesIO(rel.target_part.blob))
            n.set(attribute,new_id)
    # Keep child offset/extent, nested transforms, rotation and z-order verbatim.
    x,y,w,h=bounds;scale=min(w/shape.width,h/shape.height)
    pw,ph=round(shape.width*scale),round(shape.height*scale)
    xf=el.grpSpPr.xfrm
    xf.off.x=x+(w-pw)//2;xf.off.y=y+(h-ph)//2;xf.ext.cx=pw;xf.ext.cy=ph
    slide.shapes._spTree.insert_element_before(el,"p:extLst")
    return id_map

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
destinations={}
for row in s["pages"]:
    num=row["source_page"];layout=row["layout"]
    if not 1<=num<=len(old.slides) or not 0<=layout<len(new.slide_layouts):raise ValueError("invalid source page/layout")
    origin=old.slides[num-1];dest=new.slides.add_slide(new.slide_layouts[layout])
    destinations.setdefault(origin.part.partname,[]).append(dest)
    shapes={sh.shape_id:sh for sh in origin.shapes}
    omitted={int(k):v for k,v in row.get("omit",{}).items()}
    mapped=[m["shape"] for m in row["map"]];slots=[m["slot"] for m in row["map"]]
    if len(set(mapped))!=len(mapped) or len(set(slots))!=len(slots) or set(mapped)&set(omitted) or any(not v for v in omitted.values()):raise ValueError("overlapping mappings or unexplained omissions")
    if set(mapped)|set(omitted)!=set(shapes):raise ValueError("every source shape needs a mapping or omission reason")
    for m in row["map"]:
        sh=shapes[m["shape"]];ph=dest.placeholders[m["slot"]]
        l,t,w,h=ph.left,ph.top,ph.width,ph.height
        if sh.shape_type==MSO_SHAPE_TYPE.GROUP:
            # A top-level click is copied by the common link handler after placement.
            if sh._element.xpath("./p:nvGrpSpPr/p:cNvPr/a:hlinkClick"):
                raise ValueError("group click action needs separate mapping")
            child_ids=fit_group(sh,dest,(l,t,w,h))
            kind="editable group"
        elif sh.has_table:
            tab=sh.table;nr,nc=len(tab.rows),len(tab.columns)
            target=dest.shapes.add_table(nr,nc,l,t,w,h).table
            for j,col in enumerate(tab.columns):target.columns[j].width=round(w*col.width/sum(c.width for c in tab.columns))
            for i in range(nr):
                for j in range(nc):
                    cell=tab.cell(i,j)
                    if cell.is_merge_origin:target.cell(i,j).merge(target.cell(i+cell.span_height-1,j+cell.span_width-1))
                    if not cell.is_spanned:copy_scientific_text(cell.text_frame,target.cell(i,j).text_frame)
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
            if sh.rotation:raise ValueError("rotated picture needs explicit placement")
            scale=min(w/sh.width,h/sh.height);pw,phh=round(sh.width*scale),round(sh.height*scale)
            pic=dest.shapes.add_picture(io.BytesIO(sh.image.blob),int(l+(w-pw)/2),int(t+(h-phh)/2),pw,phh)
            pic.crop_left,pic.crop_top,pic.crop_right,pic.crop_bottom=sh.crop_left,sh.crop_top,sh.crop_right,sh.crop_bottom
            kind="picture"
        elif sh.has_text_frame and ph.has_text_frame:
            copy_scientific_text(sh.text_frame,ph.text_frame)
            kind="theme text"
        else:raise ValueError("unsupported source object: "+sh.name)
        target_shape=ph if kind=="theme text" else dest.shapes[-1]
        old_click=sh._element.xpath("./*/p:cNvPr/a:hlinkClick")
        if sh._element.xpath("./*/p:cNvPr/a:hlinkMouseOver"):raise ValueError("hover action needs explicit remap")
        if old_click:
            target_parent=target_shape._element.xpath("./*/p:cNvPr")[0]
            if target_parent.find(qn("a:hlinkClick")) is not None:raise ValueError("target template control already has an action")
            copy_link(old_click[0],origin.part,target_parent,dest.part)
        if kind!="theme text":ph._element.getparent().remove(ph._element)
        audit.append(dict(source_page=num,target_page=len(new.slides),shape=sh.shape_id,slot=m["slot"],layout=dest.slide_layout.name,kind=kind))
        if kind=="editable group":audit[-1]["source_to_target_ids"]=child_ids
    if origin.has_notes_slide:dest.notes_slide.notes_text_frame.text=origin.notes_slide.notes_text_frame.text
    if omitted:audit.append(dict(source_page=num,omitted=omitted))
if len(new.slides)!=s["total"]:raise ValueError("target count differs from workorder")
for link,part,old_target in pending_links:
    targets=destinations.get(old_target,[])
    if len(targets)!=1:
        raise ValueError("internal link target omitted or ambiguous: "+str(old_target))
    link.set(qn("r:id"),part.relate_to(targets[0].part,RT.SLIDE))
    audit.append(dict(kind="internal slide jump",source_target=str(old_target),new_target=str(targets[0].part.partname)))
new.save(out);out.with_suffix(".mapping.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
