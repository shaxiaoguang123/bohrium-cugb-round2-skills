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
grid=fig.add_gridspec(2,3,width_ratios=[1,1,1.45],height_ratios=[3,1])
fig.suptitle(s["title"],fontsize=16,weight="bold")
mapping={}
for col,key in enumerate(("question","method","result","conclusion")):
    row=s[key]
    if not row["source"] or not row["text"].strip():raise ValueError("missing evidence for "+key)
    ax=fig.add_subplot(grid[0,col] if col<3 else grid[1,:]);ax.set_axis_off()
    ax.set_title(row.get("heading",key.title()),loc="left",color="#24616c",fontsize=11)
    width=24 if col<2 else 38 if col==2 else 95
    body=ax.text(0,.97,row["text"],va="top",transform=ax.transAxes,fontsize=s.get("body_pt",10))
    body.set_gid(key+"-claim")
    text_panels.append((key,ax,body,row["text"],.69 if row.get("steps") else .63 if row.get("source_panel") or row.get("series") else .02))
    mapping[key]=dict(row)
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
        from io import BytesIO
        panel=row["source_panel"]
        if row.get("series") or row.get("steps"):raise ValueError("choose one visual encoding per panel")
        raw=cfg.parent/panel["file"]
        if raw.suffix.lower()==".pdf":
            import fitz
            with fitz.open(raw) as doc:
                number=panel["page"]
                if not 1<=number<=len(doc):raise ValueError("invalid PDF page")
                page=doc[number-1];rect=fitz.Rect(panel["crop"])
                if page.rotation or rect.is_empty or not page.rect.contains(rect):raise ValueError("inspect crop in unrotated PDF coordinates")
                pic=Image.open(BytesIO(page.get_pixmap(clip=rect,dpi=220,alpha=False).tobytes("png"))).convert("RGB")
        else:
            with Image.open(raw) as original:
                rect=panel.get("crop",[0,0,*original.size]);x,y,r,b=rect
                if not (0<=x<r<=original.width and 0<=y<b<=original.height):raise ValueError("invalid source image crop")
                pic=original.crop(rect).convert("RGB")
        visual=ax.inset_axes([.01,.04,.98,.56])
        artist=visual.imshow(pic);artist.set_gid(key+"-source-panel");visual.axis("off")
        mapping[key]["source_panel_sha256"]=hashlib.sha256(raw.read_bytes()).hexdigest()
        mapping[key]["crop_pixels"]=list(pic.size)
    if key=="result" and row.get("series"):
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
            if "{contrast}" not in row["text"]:raise ValueError("put {contrast} in the result text to keep it synchronized with the source")
            rendered_text=row["text"].replace("{contrast}",label)
            old=text_panels[-1];text_panels[-1]=(*old[:3],rendered_text,old[-1]);body.set_text(rendered_text)
            mapping[key]["text"]=rendered_text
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
out.mkdir(parents=True,exist_ok=True)
for ext in ("svg","pdf","png"):fig.savefig(out/("abstract."+ext),dpi=s.get("dpi",240))
(out/"panel-map.json").write_text(json.dumps(mapping,ensure_ascii=False,indent=2))

(out/"print-check.json").write_text(json.dumps({"size_mm":[round(v*25.4,2) for v in size],"body_pt":s.get("body_pt",10),"review_panels":review},indent=2))
if review:raise SystemExit("Print proof needs shorter copy or a revised layout: "+", ".join(review))
