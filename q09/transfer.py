"""Rebuild mapped source objects on actual target layouts and audit coverage."""
import io,json,sys
from copy import deepcopy
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.chart import XL_CHART_TYPE
from pptx.chart.data import CategoryChartData

def copy_scientific_text(source,target,keep_prototype_style=False):
    """Keep scientific inline semantics while inheriting the destination typography."""
    prototype=target.paragraphs[0]
    para_style=deepcopy(prototype._p.pPr) if keep_prototype_style else None
    run_style=deepcopy(prototype.runs[0]._r.rPr) if keep_prototype_style and prototype.runs else None
    if run_style is not None:
        for link in run_style.xpath(".//a:hlinkClick | .//a:hlinkMouseOver"):run_style.remove(link)
    target.clear()
    for i,para in enumerate(source.paragraphs):
        dest=target.paragraphs[0] if i==0 else target.add_paragraph()
        if para_style is not None:
            if dest._p.pPr is not None:dest._p.remove(dest._p.pPr)
            dest._p.insert(0,deepcopy(para_style))
        dest.level=para.level
        for child in para._p:
            if child.tag==qn("a:br"):
                dest.add_line_break();continue
            if child.tag in (qn("a:pPr"),qn("a:endParaRPr")):continue
            if child.tag!=qn("a:r"):raise ValueError("source has a field or inline object; reconcile explicitly")
            run=dest.add_run();run.text=child.findtext(qn("a:t")) or ""
            if run_style is not None:run._r.insert(0,deepcopy(run_style))
            prop=child.find(qn("a:rPr"))
            if prop is None:continue
            newprop=run._r.get_or_add_rPr()
            for k in ("baseline","b","i","u","strike","lang","altLang"):
                if prop.get(k) is not None:newprop.set(k,prop.get(k))
            for lk in prop:
                if lk.tag==qn("a:hlinkClick"):
                    rid=lk.get(qn("r:id"))
                    if not rid or lk.get("action"):raise ValueError("action or slide links require an explicit remap")
                    rel=source.part.rels[rid]
                    if not rel.is_external:raise ValueError("internal hyperlink requires page mapping")
                    run.hyperlink.address=rel.target_ref
                if lk.tag==qn("a:hlinkMouseOver"):raise ValueError("hover link requires explicit mapping")

def repeat_page(deck,sample):
    """Clone the unfilled slide on its own layout. Never share mutable chart or notes parts."""
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    rid,page=deck.part.add_slide(sample.slide_layout)
    deck.slides._sldIdLst.add_sldId(rid)
    original=sample._element
    if original.get("show") in ("0","false") or original.xpath("./p:timing | ./p:transition"):
        raise ValueError("review hidden or animated prototypes separately")
    # add_slide on the presentation part has not cached shapes. Copy before first access.
    root=page._element
    root.clear()
    root.attrib.update(original.attrib)
    for child in original:root.append(deepcopy(child))
    rel_namespace=qn("r:id").split("}")[0]+"}"
    refs={}
    for rel in sample.part.rels.values():
        if rel.reltype in (RT.NOTES_SLIDE,RT.SLIDE_LAYOUT):continue
        if rel.reltype==RT.IMAGE and not rel.is_external:
            refs[rel.rId]=page.part.relate_to(rel.target_part,RT.IMAGE)
        elif rel.reltype==RT.HYPERLINK and rel.is_external:
            refs[rel.rId]=page.part.relate_to(rel.target_ref,RT.HYPERLINK,is_external=True)
        else:raise ValueError("prototype needs explicit relationship handling: "+rel.reltype)
    for node in root.iter():
        for key,value in list(node.attrib.items()):
            if key.startswith(rel_namespace):
                if value not in refs:raise ValueError("unresolved prototype relationship")
                node.set(key,refs[value])
    return page

def number_page(shapes,config,index):
    shape=shapes[config["id"]]
    if not shape.has_text_frame or shape.text!=config["old"]:
        raise ValueError("page number placeholder changed")
    paras=shape.text_frame.paragraphs
    if len(paras)!=1 or len(paras[0].runs)!=1 or paras[0].runs[0].text!=shape.text:
        raise ValueError("use a simple static page number run")
    template=config["format"]
    if template.count("{page}")!=1:raise ValueError("page format needs one {page}")
    paras[0].runs[0].text=template.replace("{page}",str(index))

src,template,plan,out=map(Path,sys.argv[1:])
if out.resolve() in {src.resolve(),template.resolve()}:raise ValueError("keep both inputs")
old,new=Presentation(src),Presentation(template)
s=json.loads(plan.read_text());audit=[];fit_jobs=[]
samples=list(new.slides);used_samples=set()
assemble="assemble_from" in s
if assemble:
    titles=[sl.shapes.title.text if sl.shapes.title else "" for sl in samples]
    if s["assemble_from"]!=titles or "remove_examples" in s or not s["pages"]:
        raise ValueError("confirm the complete ordered prototype inventory")
    if new._element.xpath(".//p:custShowLst | .//*[local-name()='sectionLst']"):
        raise ValueError("review custom shows and sections before reassembly")
    if {r["source_page"] for r in s["pages"]}!=set(range(1,len(old.slides)+1)):
        raise ValueError("assembly requires complete source-page coverage")
    original_entries=list(new.slides._sldIdLst)
    if len(s["pages"])!=s["total"]:raise ValueError("one assembled row per final slide required")
if "remove_examples" in s and any("prototype" in r for r in s["pages"]):raise ValueError("cannot remove selected prototype pages")
if s.get("full_source_coverage"):
    covered={r["source_page"] for r in s["pages"]}
    if covered!=set(range(1,len(old.slides)+1)):raise ValueError("whole-deck plan omits a source page")
# Only remove sample slides when explicitly named by their exact current titles.
if "remove_examples" in s:
    titles=[sl.shapes.title.text if sl.shapes.title else "" for sl in new.slides]
    if s["remove_examples"]!=titles:raise ValueError("template sample inventory differs")
    for entry in list(new.slides._sldIdLst):
        new.part.drop_rel(entry.rId);new.slides._sldIdLst.remove(entry)
for row in s["pages"]:
    num=row["source_page"];layout=row["layout"]
    master=row.get("master",0)
    if not 1<=num<=len(old.slides) or not 0<=master<len(new.slide_masters):raise ValueError("invalid source page/master")
    layouts=new.slide_masters[master].slide_layouts
    if not 0<=layout<len(layouts):raise ValueError("invalid layout index in the selected master")
    selected=layouts[layout]
    if row.get("expected_layout",selected.name)!=selected.name:raise ValueError("layout name does not match template")
    prototype=row.get("prototype");origin=old.slides[num-1]
    if prototype is None:
        if assemble:raise ValueError("each assembled page needs a prototype")
        dest=new.slides.add_slide(selected);page_number=len(new.slides)
    else:
        page_number=prototype["page"]
        if not 1<=page_number<=len(samples) or (not assemble and page_number in used_samples):raise ValueError("invalid or reused prototype page")
        dest=samples[page_number-1];used_samples.add(page_number)
        if dest.slide_layout.part!=selected.part:raise ValueError("prototype uses a different layout/master")
        title=dest.shapes.title.text if dest.shapes.title else ""
        if prototype["expected_title"]!=title:raise ValueError("prototype title changed")
        if assemble:
            dest=repeat_page(new,dest)
            page_number=len(new.slides)-len(samples)
    shapes={sh.shape_id:sh for sh in origin.shapes};dest_shapes={sh.shape_id:sh for sh in dest.shapes}
    omitted={int(k):v for k,v in row.get("omit",{}).items()}
    mapped=[m["shape"] for m in row["map"]];targets=[]
    for m in row["map"]:
        if "target_shape" in m:
            if prototype is None or "slot" in m:raise ValueError("use a named prototype shape or a layout slot")
            ph=dest_shapes[m["target_shape"]]
            if ph.name!=m.get("expected_name"):raise ValueError("prototype target name changed")
        else:ph=dest.placeholders[m["slot"]]
        if prototype is not None:
            if not ph.has_text_frame:raise ValueError("select a prototype text container, not an existing graphic")
            if m.get("expected_text")!=ph.text:raise ValueError("prototype text changed; verify the target before replacing it")
        targets.append(ph)
    if len(set(mapped))!=len(mapped) or len({p.shape_id for p in targets})!=len(targets) or set(mapped)&set(omitted) or any(not v for v in omitted.values()):raise ValueError("overlapping mappings or unexplained omissions")
    if set(mapped)|set(omitted)!=set(shapes):raise ValueError("every source shape needs a mapping or omission reason")
    protected={k:sh._element.xml for k,sh in dest_shapes.items() if k not in {p.shape_id for p in targets}}
    if assemble:
        numbered=row.get("page_number")
        if numbered is not None:
            if numbered["id"] not in protected:raise ValueError("page number overlaps a mapped target")
            number_page(dest_shapes,numbered,page_number)
            protected.pop(numbered["id"])
        if sorted(row["keep_shapes"])!=sorted(protected):
            raise ValueError("classify every untouched prototype shape in keep_shapes")
    for m,ph in zip(row["map"],targets):
        sh=shapes[m["shape"]]
        if "fit" in m and not (sh.has_text_frame and ph.has_text_frame):raise ValueError("text fit requires source and destination text")
        l,t,w,h=ph.left,ph.top,ph.width,ph.height
        if sh.has_table:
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
            copy_scientific_text(sh.text_frame,ph.text_frame,prototype is not None)
            kind="theme text"
        else:raise ValueError("unsupported source object: "+sh.name)
        if kind!="theme text":
            graphic=dest.shapes[-1];ph._element.addprevious(graphic._element)
            graphic._element.xpath("./*/p:cNvPr")[0].set("id",str(ph.shape_id))
            ph._element.getparent().remove(ph._element)
        elif "fit" in m:
            fit_jobs.append(dict(page=page_number,shape=ph,policy=m["fit"]))
        audit.append(dict(source_page=num,target_page=page_number,master=master,shape=sh.shape_id,target_id=ph.shape_id,slot=m.get("slot"),layout=dest.slide_layout.name,kind=kind))
    if prototype is not None:
        after={sh.shape_id:sh._element.xml for sh in dest.shapes}
        if any(after.get(k)!=xml for k,xml in protected.items()):raise ValueError("unmapped prototype object changed")
        audit.append(dict(prototype_page=prototype["page"],target_page=page_number,preserved_shapes=sorted(protected)))
        if assemble:
            audit[-1].update(page_number=row.get("page_number"),notes="source body" if origin.has_notes_slide and origin.notes_slide.notes_text_frame else "no source notes body")
    if origin.has_notes_slide and origin.notes_slide.notes_text_frame is not None:
        notes=dest.notes_slide.notes_text_frame
        if notes is None:raise ValueError("target template has no editable notes body")
        notes.text=origin.notes_slide.notes_text_frame.text
    if omitted:audit.append(dict(source_page=num,omitted=omitted))
if assemble:
    for entry in original_entries:
        new.part.drop_rel(entry.rId)
        new.slides._sldIdLst.remove(entry)
if len(new.slides)!=s["total"]:raise ValueError("target count differs from workorder")
if fit_jobs:
    from text_fit import fit_and_render
    fitted=fit_and_render(new,fit_jobs,out)
    out.with_suffix(".fit.json").write_text(json.dumps(fitted,ensure_ascii=False,indent=2))
else:new.save(out)
out.with_suffix(".mapping.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
