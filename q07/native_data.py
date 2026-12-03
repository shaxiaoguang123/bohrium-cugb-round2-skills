"""Add documented data exhibits to template slots, or refresh an existing simple chart."""
import csv,json,math,sys
from pathlib import Path
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
src,cfg,out=map(Path,sys.argv[1:])
if src.resolve()==out.resolve():raise ValueError("keep the original deck")
deck=Presentation(src);log=[]
for order in json.loads(cfg.read_text()):
    p=order["page"]
    if type(p)!=int or not 1<=p<=len(deck.slides):raise ValueError("page out of range")
    slide=deck.slides[p-1]
    shape=next(x for x in slide.shapes if x.shape_id==order["shape_id"])
    if shape.name!=order["expect_name"]:raise ValueError("workorder no longer matches shape")
    source=cfg.parent/order["csv"]
    with source.open(encoding="utf-8-sig",newline="") as stream:
        rows=[(n,r) for n,r in enumerate(csv.DictReader(stream),1) if all(r[k]==v for k,v in order.get("where",{}).items())]
    if not rows:raise ValueError("no matching records")
    bounds=[shape.left,shape.top,shape.width,shape.height];mode=order["mode"]
    if mode=="table":
        if not shape.is_placeholder or (shape.has_text_frame and shape.text.strip()):raise ValueError("use empty template placeholder")
        cols=order["columns"];new=slide.shapes.add_table(len(rows)+1,len(cols),*bounds)
        tab=new.table
        for j,c in enumerate(cols):
            tab.cell(0,j).text=c["header"]
            for i,(n,r) in enumerate(rows,1):tab.cell(i,j).text=r[c["field"]]
    else:
        data=CategoryChartData();labels=[r[order["category"]] for n,r in rows]
        if len(labels)!=len(set(labels)):raise ValueError("duplicate categories; resolve grouping")
        data.categories=labels
        for c in order["series"]:
            vals=[float(r[c["field"]]) for n,r in rows]
            if not all(map(math.isfinite,vals)):raise ValueError("nonfinite value")
            data.add_series(c["label"],vals)
        if mode=="refresh":
            chart=shape.chart
            if len(chart.plots)!=1 or chart.chart_type not in (XL_CHART_TYPE.COLUMN_CLUSTERED,XL_CHART_TYPE.BAR_CLUSTERED,XL_CHART_TYPE.LINE) or chart._chartSpace.xpath(".//c:errBars | .//c:trendline | .//c:multiLvlStrRef"):raise ValueError("chart requires separate handling")
            prior=[dict(label=str(s.name),values=list(s.values)) for s in chart.series]
            if prior!=order["expected_series"]:raise ValueError("stale source chart")
            chart.replace_data(data);new=shape
        elif mode in ("column","line"):
            if not shape.is_placeholder or (shape.has_text_frame and shape.text.strip()):raise ValueError("use empty template placeholder")
            new=slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED if mode=="column" else XL_CHART_TYPE.LINE,*bounds,data)
            chart=new.chart;chart.has_legend=True
        else:raise ValueError("unknown mode")
        chart.value_axis.has_title=True;chart.value_axis.axis_title.text_frame.text=order["ylabel"]
    if mode!="refresh":shape._element.getparent().remove(shape._element)
    log.append(dict(workorder=order,source_records=[dict(record=n,values=r) for n,r in rows],result_shape=new.shape_id))
deck.save(out);out.with_suffix(".data-map.json").write_text(json.dumps(log,ensure_ascii=False,indent=2))
