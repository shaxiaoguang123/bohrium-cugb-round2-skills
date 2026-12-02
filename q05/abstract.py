"""Compose a one-page graphical abstract with an evidence-backed result panel."""
import csv,json,math,sys,textwrap,re
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
cfg=Path(sys.argv[1]);s=json.loads(cfg.read_text());out=Path(sys.argv[2])
plt.rcParams.update({"svg.fonttype":"none","pdf.fonttype":42,"font.family":s.get("font","DejaVu Sans")})
page_mm=s.get("size_mm")
if page_mm and (len(page_mm)!=2 or min(page_mm)<=0):raise ValueError("size_mm must contain two positive dimensions")
size=[v/25.4 for v in page_mm] if page_mm else s.get("size",[11,5.5])
fig=plt.figure(figsize=size,layout="constrained")
text_panels=[]
layout=s.get("layout","columns")
body_pt=s.get("body_pt",10);heading_pt=11;title_pt=16;scale_pt=8
limits=s.get("thumbnail_px")
if limits is not None and (not isinstance(limits,list) or len(limits)!=2 or any(type(v)!=int or v<=0 for v in limits)):
    raise ValueError("thumbnail_px must be a pair of positive pixel counts")
if layout=="result-focus" and limits:
    # Design the master for the actual fitted display size, preserving its physical aspect.
    displayed_ppi=min(limits[0]/size[0],limits[1]/size[1],s.get("dpi",240))
    body_min=s.get("thumbnail_body_px",10);scale_min=s.get("thumbnail_scale_px",9)
    if min(body_min,scale_min)<=0 or not all(map(math.isfinite,(body_min,scale_min))):raise ValueError("thumbnail font targets must be positive and finite")
    body_pt=max(body_pt,72*body_min/displayed_ppi)
    heading_pt=max(heading_pt,body_pt*.96);title_pt=max(title_pt,body_pt*1.30)
    scale_pt=max(scale_pt,72*scale_min/displayed_ppi)
if layout=="result-focus":
    fig.get_layout_engine().set(w_pad=.09,h_pad=.10)
    grid=fig.add_gridspec(3,2,width_ratios=[1,1.7],height_ratios=[1,1,.58])
    panels=[grid[0,0],grid[1,0],grid[:2,1],grid[2,:]]
elif layout=="columns":
    grid=fig.add_gridspec(2,3,width_ratios=[1,1,1.45],height_ratios=[3,1])
    panels=[grid[0,0],grid[0,1],grid[0,2],grid[1,:]]
else:raise ValueError("choose columns or result-focus layout")
fig.suptitle(s["title"],fontsize=title_pt,weight="bold")
mapping={}
for col,key in enumerate(("question","method","result","conclusion")):
    row=s[key]
    if not row["source"] or not row["text"].strip():raise ValueError("missing evidence for "+key)
    ax=fig.add_subplot(panels[col]);ax.set_axis_off()
    ax.set_title(row.get("heading",key.title()),loc="left",color="#24616c",fontsize=heading_pt)
    width=24 if col<2 else 38 if col==2 else 95
    visible=row.get("short_text",row["text"]) if layout=="result-focus" else row["text"]
    if "{contrast}" in visible and not (key=="result" and row.get("series",{}).get("contrast")):raise ValueError("unbound contrast placeholder")
    if not visible.strip():raise ValueError("empty focal-panel copy")
    body=ax.text(0,.97,visible,va="top",transform=ax.transAxes,fontsize=body_pt)
    body.set_gid(key+"-claim")
    text_panels.append((key,ax,body,visible,.69 if row.get("steps") else .32 if layout=="result-focus" and row.get("source_panel") else .63 if row.get("source_panel") or row.get("series") else .02))
    mapping[key]=dict(row,displayed_text=visible)
    if key=="method" and row.get("steps"):
        steps=row["steps"]
        if len(steps)>4:raise ValueError("select up to four supported method steps")
        for i,step in enumerate(steps):
            if not step["source"]:raise ValueError("missing step source")
            y=.63-i*.15
            ax.text(.05,y,step["label"],va="center",bbox=dict(boxstyle="round,pad=.3",facecolor="#e6f2ed",edgecolor="none"),transform=ax.transAxes,fontsize=9)
            if i:ax.add_patch(FancyArrowPatch((.02,y+.12),(.02,y+.02),transform=ax.transAxes,arrowstyle="->",mutation_scale=9))
    if "{contrast}" in row["text"] and not (key=="result" and row.get("series",{}).get("contrast")):
        raise ValueError("unbound contrast placeholder")
    if row.get("source_panel"):
        import hashlib
        from PIL import Image
        panel=row["source_panel"]
        if row.get("series") or row.get("steps"):raise ValueError("choose one visual encoding per panel")
        raw=cfg.parent/panel["file"]
        if raw.suffix.lower()==".pdf":
            import fitz
            with fitz.open(raw) as doc:
                number=panel["page"]
                from panel_locator import source_crop
                if type(number) is not int or not 1<=number<=len(doc):raise ValueError("invalid physical PDF page")
                page=doc[number-1]
                located=source_crop(page,panel,row["source"])
                rect=fitz.Rect(located["crop"])
                pixmap=page.get_pixmap(clip=rect,dpi=220,alpha=False)
                pic=Image.frombytes("RGB",(pixmap.width,pixmap.height),pixmap.samples)
                mapping[key]["pdf_source"]=dict(located,file=panel["file"],render_dpi=220)
        else:
            with Image.open(raw) as original:
                rect=panel.get("crop",[0,0,*original.size]);x,y,r,b=rect
                if not (0<=x<r<=original.width and 0<=y<b<=original.height):raise ValueError("invalid source image crop")
                pic=original.crop(rect).convert("RGB")
        visual=ax.inset_axes([.01,.04,.98,.56])
        if layout=="result-focus":
            from matplotlib.transforms import Bbox
            def near_claim(child,renderer,parent=ax,claim=body):
                box=parent.get_window_extent(renderer)
                top=min(box.y1,claim.get_window_extent(renderer).y0-renderer.points_to_pixels(4))
                # Leave a nonzero box on overlong drafts so the normal overflow report can name the panel.
                return Bbox.from_extents(box.x0,box.y0,box.x1,max(box.y0+1,top)).transformed(fig.transFigure.inverted())
            visual.set_axes_locator(near_claim);visual.set_anchor("N")
        artist=visual.imshow(pic);artist.set_gid(key+"-source-panel");visual.axis("off")
        mapping[key]["source_panel_sha256"]=hashlib.sha256(raw.read_bytes()).hexdigest()
        mapping[key]["crop_pixels"]=list(pic.size)
        if "scale_bar" in panel:
            if raw.suffix.lower()==".pdf":raise ValueError("PDF crop needs its original scale annotation or a verified native-raster calibration")
            scale=panel["scale_bar"];cal=scale["calibration"]
            measured=float(cal["length"]);native_pixels=float(cal["pixel_distance"]);length=float(scale["length"])
            if (not all(math.isfinite(v) and v>0 for v in (measured,native_pixels,length))
                    or not str(cal["unit"]).strip() or not str(cal["source"]).strip()):
                raise ValueError("require positive native horizontal calibration and its unit/source")
            size_px=length*native_pixels/measured
            margin=.06*pic.width
            if size_px>pic.width-2*margin:raise ValueError("calibrated scale bar exceeds current crop")
            side=scale.get("position","lower-right")
            if side not in ("lower-left","lower-right","upper-left","upper-right"):
                raise ValueError("select one crop corner")
            left=margin if side.endswith("left") else pic.width-margin-size_px
            y=pic.height*(.82 if side.startswith("lower") else .18)
            color=scale.get("color","white")
            line,=visual.plot([left,left+size_px],[y,y],linewidth=2,color=color,solid_capstyle="butt")
            line.set_gid(key+"-scale-line")
            label=f"{scale['length']} {cal['unit']}"
            text=visual.annotate(label,(left+size_px/2,y),xytext=(0,3),textcoords="offset points",ha="center",va="bottom",color=color,fontsize=scale_pt)
            text.set_gid(key+"-scale-label")
            mapping[key]["scale_bar"]=dict(source=cal["source"],unit=cal["unit"],physical_length=length,
                native_length_px=size_px,crop_extent=list(rect),position=side,line_id=line.get_gid(),label_id=text.get_gid())
    if key=="result" and "paired" in row.get("series",{}):
        from paired import draw_paired
        c=row["series"]
        if not c.get("contrast") or "{contrast}" not in visible:
            raise ValueError("paired result needs a source-derived visible {contrast}")
        label,pair_map,paired_chart=draw_paired(fig,ax,body,c,cfg.parent,scale_pt)
        rendered_text=visible.replace("{contrast}",label)
        old=text_panels[-1];text_panels[-1]=(*old[:3],rendered_text,.38)
        body.set_text(rendered_text)
        mapping[key].update(text=row["text"].replace("{contrast}",label),displayed_text=rendered_text,paired_audit=pair_map)
    elif key=="result" and row.get("series"):
        c=row["series"]
        with (cfg.parent/c["csv"]).open(encoding="utf-8-sig",newline="") as f:obs=list(csv.DictReader(f))
        vals=[float(o[c["value"]]) for o in obs]
        if not vals or not all(map(math.isfinite,vals)):raise ValueError("unusable result data")
        cats=[o[c["category"]] for o in obs]
        if len(cats)!=len(set(cats)):raise ValueError("summarize repeats with the appropriate experimental unit first")
        chart=ax.inset_axes([.13,.12,.83,.52]);bars=chart.bar(range(len(cats)),vals,color="#45858c");chart.set_xticks(range(len(cats)),cats);chart.set_ylabel(c["ylabel"],fontsize=8)
        for i,b in enumerate(bars,2):b.set_gid("result-record-"+str(i))
        limits=c.get("interval")
        intervals=[]
        if limits:
            if not limits.get("kind","").strip():raise ValueError("identify the supplied confidence/prediction interval")
            for i,(record,value) in enumerate(zip(obs,vals),2):
                lo,hi=float(record[limits["lower"]]),float(record[limits["upper"]])
                if not all(map(math.isfinite,(lo,hi))) or not lo<=value<=hi:
                    raise ValueError("source limits fail to bracket estimate at CSV record "+str(i))
                intervals.append({"csv_record":i,"lower":lo,"upper":hi})
            chart.errorbar(range(len(vals)),vals,yerr=[[v-r["lower"] for r,v in zip(intervals,vals)],
                         [r["upper"]-v for r,v in zip(intervals,vals)]],fmt="none",ecolor="#243848",capsize=3)
            chart.set_xlabel(limits["kind"],fontsize=8)
            mapping[key]["uncertainty"]=dict(limits,records=intervals)
        contrast=c.get("contrast")
        if contrast:
            reference,target=contrast["reference"],contrast["target"]
            if target==reference or reference not in cats or target not in cats:raise ValueError("declare different observed reference and target groups")
            if not contrast["unit"].strip():raise ValueError("contrast requires the value's scientific unit")
            indices=[cats.index(k) for k in (reference,target)]
            try:base,end=[Decimal(obs[idx][c["value"]]) for idx in indices]
            except InvalidOperation as e:raise ValueError("invalid decimal estimate") from e
            delta=end-base
            if contrast.get("relative") and base<=0:raise ValueError("relative change needs a positive reference")
            relative=(delta/base*100) if contrast.get("relative") else None
            precision=contrast.get("decimals",2)
            if type(precision)!=int or not 0<=precision<=10:raise ValueError("decimals must be between 0 and 10")
            quantum=Decimal(1).scaleb(-precision)
            delta_unit="pp" if contrast["unit"]=="%" else contrast["unit"]
            label=f"{target} − {reference} = {delta.quantize(quantum,rounding=ROUND_HALF_UP):+.{precision}f} {delta_unit}"
            if relative is not None:label+=f" ({relative.quantize(quantum,rounding=ROUND_HALF_UP):+.{precision}f}%)"
            if "{contrast}" not in visible:raise ValueError("put {contrast} in the result text to keep it synchronized with the source")
            rendered_text=visible.replace("{contrast}",label)
            old=text_panels[-1];text_panels[-1]=(*old[:3],rendered_text,old[-1]);body.set_text(rendered_text)
            mapping[key]["text"]=row["text"].replace("{contrast}",label);mapping[key]["displayed_text"]=rendered_text
            mapping[key]["contrast_audit"]={"reference":reference,"target":target,"records":[j+2 for j in indices],
                       "reference_value":str(base),"target_value":str(end),"target_minus_reference":str(delta),
                       "relative_percent":str(relative) if relative is not None else None,
                       "unit":contrast["unit"],"difference_unit":delta_unit,"visible_label":label}
        chart.tick_params(labelsize=8);chart.spines[["right","top"]].set_visible(False)
        mapping["result"]["source_records"]=[dict(csv_record=i,category=k,value=v) for i,(k,v) in enumerate(zip(cats,vals),2)]
# Wrap against the measured printable width, including scripts without word spaces.
for _,_,body,_,_ in text_panels:body.set_in_layout(False)
fig.canvas.draw()
renderer=fig.canvas.get_renderer()
review=[]
for key,ax,body,text,floor in text_panels:
    font=body.get_fontproperties()
    available=ax.get_window_extent(renderer).width*.97
    tokens=re.findall(r"[\u2e80-\u9fff]|[^\s\u2e80-\u9fff]+|[ \t]+|\n",text)
    lines=[];line=""
    for token in tokens:
        if token=="\n":
            lines.append(line.rstrip());line="";continue
        trial=line+token
        if line.strip() and renderer.get_text_width_height_descent(trial,font,False)[0]>available:
            lines.append(line.rstrip());line=token.lstrip()
        else:line=trial
    lines.append(line.rstrip());body.set_text("\n".join(lines))
    bounds=body.get_window_extent(renderer);limit=ax.transAxes.transform((0,floor))[1]
    if bounds.width>available+1 or bounds.y0<limit:review.append(key)
    mapping[key]["claim_id"]=key+"-claim"
    mapping[key]["print_lines"]=lines
if "paired_audit" in mapping["result"]:
    fig.canvas.draw()
    # Validate the final chart after wrapping the headline and applying the data inset locator.
    chart_box=paired_chart.get_window_extent(fig.canvas.get_renderer())
    parent_box=paired_chart.get_tightbbox(fig.canvas.get_renderer())
    result_panel=next(ax for name,ax,_,_,_ in text_panels if name=="result")
    panel_box=result_panel.get_window_extent(fig.canvas.get_renderer())
    if chart_box.height<fig.canvas.get_renderer().points_to_pixels(scale_pt*3.5) or parent_box.x0<panel_box.x0-2 or parent_box.x1>panel_box.x1+2:
        review.append("result-paired-layout")
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("abstract."+ext),dpi=s.get("dpi",240))
(out/"panel-map.json").write_text(json.dumps(mapping,ensure_ascii=False,indent=2))

proof={"layout":layout}
if "thumbnail_px" in s:
    from PIL import Image
    limits=s["thumbnail_px"]
    if not isinstance(limits,list) or len(limits)!=2 or any(type(v)!=int or v<1 for v in limits):
        raise ValueError("thumbnail_px must be a pair of positive pixel counts")
    with Image.open(out/"abstract.png") as rendered:
        rendered.thumbnail(tuple(limits),Image.Resampling.LANCZOS);rendered.save(out/"thumbnail.png")
        proof["thumbnail_pixels"]=list(rendered.size)
(out/"print-check.json").write_text(json.dumps({**proof,"size_mm":[round(v*25.4,2) for v in size],"body_pt":body_pt,"requested_body_pt":s.get("body_pt",10),"scale_label_pt":scale_pt,"review_panels":review},indent=2))
if review:raise SystemExit("Print proof needs shorter copy or a revised layout: "+", ".join(review))
