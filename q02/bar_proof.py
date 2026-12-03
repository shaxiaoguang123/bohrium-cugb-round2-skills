"""Correct ordinary SVG columns and recover values independently from the printed result."""
import csv,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
import fitz
from lxml import etree as E
from PIL import Image
from interval_edit import number,serialized
from svg_proof import browser_pdf

def require(ok,msg):
    if not ok:raise ValueError(msg)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def rows(path,p):
    out={}
    with path.open(encoding="utf-8-sig",newline="") as f:
        r=csv.DictReader(f);fields=r.fieldnames or []
        needed={p["key"],p["value"],p["unit_column"],*p.get("where",{})}
        require(len(fields)==len(set(fields)) and needed<=set(fields),"missing or duplicate columns")
        for i,row in enumerate(r,1):
            require(None not in row and None not in row.values(),"malformed source record")
            if any(row[k]!=v for k,v in p.get("where",{}).items()):continue
            key=row[p["key"]]
            require(key.strip() and key not in out,"ambiguous category")
            require(row[p["unit_column"]]==p["unit"],"source unit mismatch")
            out[key]=(i,number(row[p["value"]]))
    require(out and set(out)==set(p["bars"]),"map every selected category exactly once")
    return out

def scale(ticks):
    pairs=sorted(ticks)
    require(len(pairs)>=3 and len(dict(pairs))==len(pairs),"use three or more distinct labelled ticks")
    (lo,y0),(hi,y1)=pairs[0],pairs[-1]
    slope=(y1-y0)/(hi-lo);zero=y0-lo*slope
    require(lo<=0<=hi and slope<0 and all(abs(y-(zero+slope*v))<.2 for v,y in pairs),"inconsistent linear ticks or zero outside axis")
    return lo,hi,zero,slope

def proof(pdf,png,p,geometry,tick_x):
    with fitz.open(pdf) as doc,Image.open(png) as im:
        require(len(doc)==1,"expected one page")
        pg=doc[0];pw,ph=pg.rect.width,pg.rect.height
        require(abs(pw*25.4/72-p["width_mm"])<.35,"printed width differs")
        spans=[s for b in pg.get_text("dict")["blocks"] for line in b.get("lines",[]) for s in line["spans"] if s["text"].strip()]
        require(spans and all(s["size"]+.05>=p["min_pt"] and pg.rect.contains(fitz.Rect(s["bbox"])) and "�" not in s["text"] for s in spans),"font too small, missing or off page")
        fonts=pg.get_fonts()
        require(fonts and all(doc.extract_font(f[0])[3] for f in fonts),"PDF font not embedded")
        text=" ".join(pg.get_text().split());require(p["axis_title"] in text,"printed axis title missing")
        # Locate vector tick strokes by their common right edge. Pair each with the
        # nearest printed numeral to its left, never with a planned y coordinate.
        words=pg.get_text("words");ticks=[]
        for path in pg.get_drawings():
            for item in path["items"]:
                if item[0]!="l":continue
                a,b=item[1:3]
                if abs(a.y-b.y)>.1 or abs(max(a.x,b.x)-tick_x*pw)>1 or not 1<abs(a.x-b.x)<.08*pw:continue
                near=[w for w in words if w[2]<=min(a.x,b.x)+.5 and min(a.x,b.x)-w[2]<.1*pw and w[1]-1<=a.y<=w[3]+1]
                require(near,"PDF tick lacks a numeric label")
                ticks.append((float(number(max(near,key=lambda w:w[2])[4])),a.y))
        require(len(ticks)==len(p["ticks"]),"cannot isolate all printed tick marks")
        lo,hi,zero,slope=scale(ticks)
        pixels=im.convert("RGB");sx,sy=im.width/pw,im.height/ph
        measured=[]
        for g in geometry:
            cx=g["center"]*pw
            label=[w for w in words if w[4]==g["key"] and abs((w[0]+w[2])/2-cx)<g["width"]*pw/2]
            require(len(label)==1 and label[0][1]>max(y for _,y in ticks)-1,"category missing below its column")
            value=float(g["value"]);rgb=tuple(bytes.fromhex(g["color"][1:]))
            # Three vertical scans detect partial masking and a misleading clipped export.
            readings=[]
            for f in (-.28,0,.28):
                x=round((cx+f*g["width"]*pw)*sx)
                ys=[y for y in range(max(0,round((zero+slope*hi)*sy)-2),min(im.height,round((zero+slope*lo)*sy)+3))
                    if max(abs(a-b) for a,b in zip(pixels.getpixel((x,y)),rgb))<=12]
                if not ys:
                    require(value==0,"missing printed column")
                    readings.append(0.);continue
                require(len(ys)==ys[-1]-ys[0]+1,"interrupted printed column")
                ends=[ys[0]/sy,(ys[-1]+1)/sy]
                edge=max(ends,key=lambda y:abs(y-zero))
                require(min(abs(y-zero) for y in ends)*sy<=2,"printed column detached from zero")
                readings.append((edge-zero)/slope)
            tol=2/(sy*abs(slope))
            require(all(abs(v-value)<=tol for v in readings),"printed height differs from source")
            label=g["label"]
            require(any(w[4]==label and abs((w[0]+w[2])/2-cx)<g["width"]*pw/2 and abs((w[1]+w[3])/2-(zero+slope*value))<24 for w in words),"printed value label absent or detached")
            measured.append(dict(**g,recovered=readings,tolerance_two_pixels=tol))
        return dict(width_mm=pw*25.4/72,minimum_pt=min(s["size"] for s in spans),embedded_fonts=[f[3] for f in fonts],pdf_ticks=ticks,columns=measured)

def main(src,plan,out):
    p=json.loads(plan.read_text());base=plan.parent
    old,new=[base/p[k] for k in ("before","after")]
    first,last=rows(old,p),rows(new,p)
    doc=E.parse(str(src),E.XMLParser(no_network=True,resolve_entities=False))
    root=doc.getroot();ids=doc.xpath("//*[@id]");nodes={n.get("id"):n for n in ids}
    require(len(nodes)==len(ids),"duplicate SVG id")
    vx,vy,w,h=map(float,re.split(r"[ ,]+",root.get("viewBox","")))
    require(w>0 and h>0 and p["width_mm"]>0 and p["min_pt"]>0 and p["unit"].strip() and p["unit"] in p["axis_title"],"invalid page, font or unit")
    def obj(k,tag):
        n=nodes[k]
        require(E.QName(n).localname==tag and not any(e.get("transform") for e in [n,*n.iterancestors()]),"use simple untransformed "+tag)
        return n
    def attr(n,k):return float(number(n.get(k)))
    ticks=[];xs=[]
    for pair in p["ticks"]:
        line=obj(pair["mark"],"line");label=obj(pair["label"],"text")
        require(attr(line,"y1")==attr(line,"y2"),"use horizontal ticks")
        ticks.append((float(number(label.text)),attr(line,"y1")));xs.append(max(attr(line,"x1"),attr(line,"x2")))
    require(max(xs)-min(xs)<.01,"tick marks on different axes")
    lo,hi,zero,slope=scale(ticks)
    locks={k:E.tostring(nodes[k],method="c14n") for k in p.get("protected",[])}
    bar_ids=[b[k] for b in p["bars"].values() for k in ("id","readout")]
    require(len(set(bar_ids))==len(bar_ids),"use unique bar and label IDs")
    result=[]
    for key,b in p["bars"].items():
        rect=obj(b["id"],"rect");text=obj(b["readout"],"text")
        require(not len(text) and text.text==serialized(first[key][1]),"stale editable value")
        a,z=float(first[key][1]),float(last[key][1]);start=zero+slope*a;end=zero+slope*z
        require(0<=a<=hi and 0<=z<=hi,"value outside calibrated axis")
        require(abs(attr(rect,"y")-min(zero,start))<.03 and abs(attr(rect,"height")-abs(start-zero))<.03,"stale column geometry")
        require(re.fullmatch("#[0-9a-fA-F]{6}",b["color"]),"give the intended solid fill")
        if "remove_clip" in b:
            require(rect.get("clip-path")==b["remove_clip"] and b.get("reason","").strip(),"stale or unexplained local clip")
            del rect.attrib["clip-path"]
        if first[key][1]!=last[key][1]:
            rect.set("y",str(min(zero,end)));rect.set("height",str(abs(end-zero)))
            text.set("y",str(attr(text,"y")+end-start))
            text.text=serialized(last[key][1])
        result.append(dict(key=key,id=b["id"],readout=b["readout"],before_record=first[key][0],after_record=last[key][0],
            value=str(last[key][1]),label=text.text,color=b["color"],center=(attr(rect,"x")+attr(rect,"width")/2-vx)/w,width=attr(rect,"width")/w))
    require(all(E.tostring(nodes[k],method="c14n")==v for k,v in locks.items()),"protected object changed")
    root.set("width",str(p["width_mm"])+"mm");root.set("height",str(p["width_mm"]*h/w)+"mm")
    dpi=p["dpi"];require(type(dpi)==int and dpi>0,"positive integer DPI required")
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        t=Path(tmp);svg=t/"figure.svg";pdf=t/"figure.pdf";png=t/"figure.png"
        require(not {src.resolve(),plan.resolve(),old.resolve(),new.resolve()}&{(out/n).resolve() for n in ("figure.svg","figure.pdf","figure.png","figure.tif","publication.json")},"use a separate output folder")
        doc.write(str(svg),encoding="UTF-8",xml_declaration=True)
        browser_pdf(svg,pdf,root)
        subprocess.run(["pdftoppm","-singlefile","-r",str(dpi),"-png",str(pdf),str(t/"figure")],check=True)
        report=proof(pdf,png,p,result,(xs[0]-vx)/w)
        with Image.open(png) as im:im.convert("RGB").save(t/"figure.tif",compression="tiff_lzw",dpi=(dpi,dpi))
        with Image.open(t/"figure.tif") as im:
            require(im.mode=="RGB" and all(abs(v-dpi)<.1 for v in im.info["dpi"]),"TIFF metadata mismatch")
            report.update(tiff_pixels=list(im.size),dpi=dpi)
        report.update(plan=p,original_sha256=sha(src),before_sha256=sha(old),after_sha256=sha(new),files={f.name:sha(f) for f in t.iterdir()})
        (t/"publication.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
        for f in t.iterdir():os.replace(f,out/f.name)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
