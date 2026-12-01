"""Add documented data exhibits to template slots, or refresh an existing simple chart."""
import csv,json,math,sys
from pathlib import Path
from pptx import Presentation
from pptx.chart.data import CategoryChartData,XyChartData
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
    wants_intervals=any("interval" in spec for spec in order.get("series",[]))
    if wants_intervals and mode not in ("column","line"):
        raise ValueError("custom intervals currently require creation of a native column or line chart")
    if mode=="table":
        if not shape.is_placeholder or (shape.has_text_frame and shape.text.strip()):raise ValueError("use empty template placeholder")
        cols=order["columns"];new=slide.shapes.add_table(len(rows)+1,len(cols),*bounds)
        tab=new.table
        for j,c in enumerate(cols):
            tab.cell(0,j).text=c["header"]
            for i,(n,r) in enumerate(rows,1):tab.cell(i,j).text=r[c["field"]]
    elif mode in ("xy","xy_line"):
        if not shape.is_placeholder or (shape.has_text_frame and shape.text.strip()):
            raise ValueError("use an empty target placeholder for the XY chart")
        data=XyChartData()
        mapping=[]
        for c in order["series"]:
            series=data.add_series(c["label"])
            subset=[(n,r) for n,r in rows if all(r[k]==v for k,v in c.get("where",{}).items())]
            if not subset:raise ValueError("no records for XY series "+c["label"])
            points=[(float(r[c["x"]]),float(r[c["y"]]),n) for n,r in subset]
            if not all(math.isfinite(x) and math.isfinite(y) for x,y,_ in points):
                raise ValueError("non-finite XY value")
            if mode=="xy_line":
                points.sort(key=lambda point:point[0])
                if len({x for x,_,_ in points})!=len(points):
                    raise ValueError("multiple y values for one x: use scatter or summarize with evidence")
            for x,y,n in points:
                series.add_data_point(x,y)
                mapping.append(dict(series=c["label"],x=x,y=y,record=n,x_field=c["x"],y_field=c["y"]))
        chart_type=XL_CHART_TYPE.XY_SCATTER if mode=="xy" else XL_CHART_TYPE.XY_SCATTER_LINES
        new=slide.shapes.add_chart(chart_type,*bounds,data)
        chart=new.chart;chart.has_legend=len(order["series"])>1
        # Both scatter axes are numerical value axes; category_axis is not an X-axis accessor here.
        axes=chart._chartSpace.xpath(".//c:plotArea/c:valAx")
        from pptx.chart.axis import ValueAxis
        from pptx.oxml.ns import qn
        order_ids=[n.get("val") for n in chart._chartSpace.xpath(".//c:scatterChart/c:axId")]
        for axis_id,label in zip(order_ids,(order["xlabel"],order["ylabel"])):
            if not label.strip():raise ValueError("axis title required")
            axis_el=next(ax for ax in axes if ax.find(qn("c:axId")).get("val")==axis_id)
            axis=ValueAxis(axis_el);axis.has_title=True;axis.axis_title.text_frame.text=label
    else:
        data=CategoryChartData();labels=[r[order["category"]] for n,r in rows]
        if len(labels)!=len(set(labels)):raise ValueError("duplicate categories; resolve grouping")
        data.categories=labels
        for c in order["series"]:
            vals=[float(r[c["field"]]) for n,r in rows]
            if not all(map(math.isfinite,vals)):raise ValueError("nonfinite value")
            label=c["label"]
            if c.get("interval") and c["interval"]["kind"] not in label:
                label+=f' ({c["interval"]["kind"]})'
            data.add_series(label,vals)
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
    if wants_intervals:
        from intervals import attach
        interval_log=attach(chart,order["series"],rows)
    if mode!="refresh":shape._element.getparent().remove(shape._element)
    log.append(dict(workorder=order,source_records=[dict(record=n,values=r) for n,r in rows],result_shape=new.shape_id))
    if wants_intervals:log[-1]["intervals"]=interval_log
    if mode in ("xy","xy_line"):log[-1]["xy_points"]=mapping
deck.save(out);out.with_suffix(".data-map.json").write_text(json.dumps(log,ensure_ascii=False,indent=2))
