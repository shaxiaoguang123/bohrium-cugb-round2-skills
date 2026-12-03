"""Equal physical fields for two supplied, independently calibrated image records."""
import hashlib,json,math
from pathlib import Path
import fitz
import matplotlib.pyplot as plt
from PIL import Image,ImageOps,ImageDraw
from evidence import evidence,matches

def require(check,msg):
    if not check:raise ValueError(msg)

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def cite(base,ref):
    path=base/ref["file"]
    require(matches(ref["quote"],str(evidence(path,ref))),"excerpt absent at source locator")
    return dict(ref,sha256=digest(path))

def compose(s,base,out,size):
    opts=s["comparison"];unit=opts["unit"];fw,fh=opts["field"];bar=opts["bar"]
    require(unit.strip() and all(math.isfinite(v) and v>0 for v in (fw,fh,bar)) and bar<=fw*.48,"bad common field or scale")
    require(len(opts["images"])==2,"supply exactly two images")
    dpi=s.get("dpi",240);limits=s["thumbnail_px"]
    require(len(limits)==2 and min(limits)>0,"specify the thumbnail window")
    # Work in display pixels. Map to the publisher's physical page without stretching.
    ppi=min(limits[0]/size[0],limits[1]/size[1],dpi)
    w,h=[x*ppi for x in size];minimum=max(s.get("thumbnail_body_px",11),s.get("body_pt",9)*ppi/72)
    require(minimum>0,"positive font floor required")
    fig=plt.figure(figsize=size,facecolor="white")
    fig.canvas.draw();renderer=fig.canvas.get_renderer()
    navy="#142f47";teal="#006858";ink="#233746"
    contexts=Image.new("RGB",(1000,380),"white")
    texts=[];ledger={};pad=w*.035;gap=w*.045;slot=(w-2*pad-gap)/2
    def label(key,text,x,top,width,factor=1,color=ink,bold=False,lines=1):
        require(text.strip() and key not in ledger,"empty or duplicate label")
        t=fig.text(x/w,1-top/h,"",va="top",color=color,weight="bold" if bold else "normal",
                   fontsize=minimum*factor*72/ppi,parse_math=False,linespacing=1.14)
        t.set_gid(key)
        import re
        rows=[""]
        for tok in re.findall(r"[\u2e80-\u9fff]|[^\s\u2e80-\u9fff]+|\s+",text):
            trial=rows[-1]+tok
            width_px=renderer.get_text_width_height_descent(trial,t.get_fontproperties(),False)[0]*ppi/fig.dpi
            if width_px>width and rows[-1].strip():rows.append(tok.lstrip())
            else:rows[-1]=trial
        t.set_text("\n".join(v.strip() for v in rows))
        box=t.get_window_extent(renderer)
        require(len(rows)<=lines and box.width*ppi/fig.dpi<=width+1,"shorten "+key+" or enlarge the target")
        texts.append((key,t));ledger[key]=dict(displayed=t.get_text())
        return top+box.height*ppi/fig.dpi
    def claim(key,y,factor,color,bold,lines=1):
        row=s[key];ref=cite(base,row["citation"])
        text=row.get("short_text",row["text"])
        require(all(term in text and term in ref["quote"] for term in row.get("keep",[])),"missing protected scope or condition")
        bottom=label(key+"-claim",text,pad,y,w-2*pad,factor,color,bold,lines)
        ledger[key+"-claim"].update(source=ref,full_text=row["text"])
        return bottom
    y=claim("question",minimum,1.58,navy,True,2)
    y=claim("method",y+.38*minimum,1.07,ink,False,2)+minimum
    # Reserve measured conclusion and scope heights before choosing the shared image scale.
    r=claim("result",0,1.37,teal,True,2)
    c=claim("conclusion",0,1.03,ink,False,2)
    bottom=h-minimum-c
    texts[-1][1].set_y(1-bottom/h)
    bottom-=r+.34*minimum
    texts[-2][1].set_y(1-bottom/h)
    headers=[]
    for i,row in enumerate(opts["images"]):
        headers.append(label("group-"+str(i+1),row["label"],pad+i*(slot+gap),y,slot,1.16,navy,True))
    top=max(headers)+minimum*.44
    image_w=min(slot,(bottom-top-3.15*minimum)*fw/fh);image_h=image_w*fh/fw
    require(image_w>=slot*.54 and image_h>=minimum*5,"insufficient image area; shorten copy or change aspect")
    for i,row in enumerate(opts["images"]):
        path=base/row["file"];ref=row["record"]
        # Machine-readable calibration must bind the actual image, not just a free-text scale.
        record=json.loads(evidence(base/ref["file"],ref))
        require(record["file"]==row["file"] and record["label"]==row["label"] and record["unit"]==unit,"wrong image, condition label or unit")
        dx,dy=record["units_per_pixel"]
        require(all(math.isfinite(v) and v>0 for v in (dx,dy)),"invalid calibration")
        left,upper=row["origin_px"]
        require(type(left)==type(upper)==int and min(left,upper)>=0,"invalid crop origin")
        nx,ny=round(fw/dx),round(fh/dy)
        require(nx>0 and ny>0 and math.isclose(nx*dx,fw,rel_tol=1e-7) and math.isclose(ny*dy,fh,rel_tol=1e-7),"field must be representable at native pixel spacing")
        crop=[left,upper,left+nx,upper+ny]
        with Image.open(path) as im:
            require(im.getexif().get(274,1)==1 and im.mode in ("L","RGB"),"use an oriented L/RGB source or document a separate conversion")
            require(crop[2]<=im.width and crop[3]<=im.height,"crop would exceed original image")
            pic=im.crop(crop).convert("RGB")
            preview=im.convert("RGB");preview.thumbnail((476,350))
            pen=ImageDraw.Draw(preview)
            bounds=[round(v*k) for v,k in zip(crop,[preview.width/im.width,preview.height/im.height]*2)]
            pen.rectangle(bounds,outline="white",width=5);pen.rectangle(bounds,outline="#bc1b33",width=3)
            contexts.paste(preview,(i*500+12,24))
            ImageDraw.Draw(contexts).text((i*500+12,4),f"{i+1}    native crop {crop}",fill="black")
        x=pad+i*(slot+gap)+(slot-image_w)/2
        ax=fig.add_axes([x/w,1-(top+image_h)/h,image_w/w,image_h/h])
        ax.set_gid("field-"+str(i+1));ax.set_axis_off()
        ax.imshow(pic,aspect="auto",interpolation="nearest").set_gid("pixels-"+str(i+1))
        yy=top+image_h+minimum
        line=plt.Line2D([x/w,(x+image_w*bar/fw)/w],[1-yy/h]*2,transform=fig.transFigure,
                        color=navy,linewidth=2*72/ppi,solid_capstyle="butt")
        line.set_gid("scale-"+str(i+1));fig.add_artist(line)
        end=x+image_w*bar/fw+minimum*.5
        label("unit-"+str(i+1),str(bar)+" "+unit,end,yy-.6*minimum,x+image_w-end,1,navy)
        ledger["group-"+str(i+1)].update(file=row["file"],image_sha256=digest(path),record=ref,
            calibration_sha256=digest(base/ref["file"]),calibration=record,crop_native_px=crop,
            field=[fw,fh],unit=unit,bar=bar,scale_id=line.get_gid(),image_id="pixels-"+str(i+1))
    require(opts["images"][0]["label"]!=opts["images"][1]["label"],"distinguish the conditions")
    out.mkdir(parents=True,exist_ok=True)
    for ext in ("svg","pdf","png"):fig.savefig(out/("abstract."+ext),dpi=dpi)
    plt.close(fig)
    contexts.save(out/"crop-context.png")
    with Image.open(out/"abstract.png") as im:
        im.thumbnail(tuple(limits),Image.Resampling.LANCZOS);im.save(out/"thumbnail.png")
        ImageOps.grayscale(im).save(out/"thumbnail-gray.png")
        pixels=list(im.size)
    with fitz.open(out/"abstract.pdf") as doc:
        require(len(doc)==1,"expected one page")
        page=doc[0];spans=[span for block in page.get_text("dict",flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)["blocks"] for line in block["lines"] for span in line["spans"] if span["text"].strip()]
        floor=min(x["size"] for x in spans)*pixels[0]/page.rect.width
        require(floor+.15>=minimum,"exported thumbnail font too small")
        require(all(page.rect.contains(fitz.Rect(x["bbox"])) and "�" not in x["text"] for x in spans),"clipping or missing glyph in PDF")
        for key,t in texts:
            wanted="".join(t.get_text().split())
            require(wanted in "".join(page.get_text().split()),"missing PDF label "+key)
    (out/"panel-map.json").write_text(json.dumps(ledger,ensure_ascii=False,indent=2))
    (out/"print-check.json").write_text(json.dumps(dict(layout="comparison",thumbnail_pixels=pixels,smallest_nominal_px=floor,
        field=[fw,fh],unit=unit,displayed_field_width_px=image_w,review_panels=[]),indent=2))
