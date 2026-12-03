"""Replace a cited picture instance in an existing deck and check the actual PDF."""
import io,json,os,re,sys,tempfile
from pathlib import Path
import fitz
from PIL import Image,ImageChops,ImageFilter,ImageStat
from pptx import Presentation
from pptx.oxml.ns import qn
from deck_diff import inventory,sha
from deck_proof import render,raster

def require(test,msg):
    if not test:raise ValueError(msg)

def norm(text):return " ".join(text.split())

def contains(text,token):
    # Keep a figure number or panel suffix whole, including decimal measurements.
    word=norm(token)
    if not word:return False
    return re.search(r"(?<![A-Za-z0-9])"+re.escape(word)+r"(?![A-Za-z0-9]|[.]\d)",norm(text)) is not None

def inspect(src,paper,number):
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    deck=Presentation(src)
    rows=[]
    for i,sl in enumerate(deck.slides,1):
        shapes=[]
        for sh in sl.shapes:
            obj=dict(shape_id=sh.shape_id,name=sh.name)
            if sh.shape_type==MSO_SHAPE_TYPE.PICTURE:obj["old_image_sha256"]=sha(sh.image.blob)
            if sh.has_text_frame:obj["text"]=sh.text
            shapes.append(obj)
        rows.append(dict(page=i,shapes=shapes,notes=inventory(sl)["@notes"]["text"]))
    with fitz.open(paper) as doc:
        require(1<=number<=len(doc),"wrong physical PDF page")
        page=doc[number-1]
        print(json.dumps(dict(slides=rows,page_pt=list(page.rect),blocks=[list(b[:5]) for b in page.get_text("blocks")]),ensure_ascii=False))

def select(slide,key):
    hits=[s for s in slide.shapes if s.shape_id==key]
    require(len(hits)==1,"expected one top-level shape")
    return hits[0]

def wording(frame,change):
    old,new=change["old"],change["new"]
    require(old.strip() and new.strip() and not any(c in new for c in "\r\n\v"),"supply one plain replacement span")
    runs=[r for p in frame.paragraphs for r in p.runs if old in r.text]
    require(len(runs)==1 and frame.text.count(old)==1,"stale or split caption/notes text")
    r=runs[0]
    require(not r._r.xpath(".//a:hlinkClick | .//a:hlinkMouseOver"),"update linked caption explicitly")
    r.text=r.text.replace(old,new)

def extract(base,ref):
    path=base/ref["file"]
    with fitz.open(path) as doc:
        require(1<=ref["page"]<=len(doc),"wrong physical PDF page")
        pg=doc[ref["page"]-1];box=fitz.Rect(ref["box_pt"])
        require(not pg.rotation and not box.is_empty and pg.rect.contains(box),"use an unrotated in-page PDF region")
        text=norm(pg.get_text(clip=box))
        require(ref["inside"] and all(contains(text,x) for x in ref["inside"]),"required panel label, unit or legend outside crop")
        quote=norm(ref["quote"])
        require(quote and quote in norm(pg.get_text()),"source caption excerpt absent")
        dpi=ref.get("dpi",240)
        require(type(dpi)==int and 72<=dpi<=600,"choose 72–600 dpi")
        pix=pg.get_pixmap(clip=box,dpi=dpi,alpha=False,colorspace=fitz.csRGB)
        return pix.tobytes("png"),sha(path.read_bytes()),[pix.width,pix.height]

def swap(slide,shape,png,dim,op):
    require(shape._element.tag==qn("p:pic") and not shape.rotation,"use an ordinary unrotated picture")
    pic=shape._element
    require(not pic.xpath(".//a:blip/a:extLst | .//a:xfrm[@flipH='1' or @flipV='1'] | .//a:blip[@r:link]"),"inspect linked, mirrored or alternate picture data manually")
    require(sha(shape.image.blob)==op["old_image_sha256"],"stale picture")
    x,y,w,h=shape.left,shape.top,shape.width,shape.height
    blip=pic.xpath("./p:blipFill/a:blip")[0]
    old=blip.get(qn("r:embed"))
    _,rid=slide.part.get_or_add_image_part(io.BytesIO(png))
    blip.set(qn("r:embed"),rid)
    if not any(old in node.attrib.values() for node in slide._element.iter()):
        slide.part.drop_rel(old)
    shape.crop_top=shape.crop_bottom=shape.crop_left=shape.crop_right=0
    scale=min(w/dim[0],h/dim[1])
    shape.width,shape.height=[round(k*scale) for k in dim]
    shape.left=x+(w-shape.width)//2;shape.top=y+(h-shape.height)//2
    meta=pic.xpath("./p:nvPicPr/p:cNvPr")[0]
    require(op["alt"].strip(),"describe the replacement panel")
    meta.set("descr",op["alt"]);meta.attrib.pop("title",None)

def compare(page,deck,shape,png):
    sx,sy=page.rect.width/deck.slide_width,page.rect.height/deck.slide_height
    box=fitz.Rect(shape.left*sx,shape.top*sy,(shape.left+shape.width)*sx,(shape.top+shape.height)*sy)
    require(page.rect.contains(box),"panel extends outside page")
    pix=page.get_pixmap(clip=box,matrix=fitz.Matrix(2,2),alpha=False)
    actual=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
    expected=Image.open(io.BytesIO(png)).convert("RGB")
    # Compare against the rendered page, so another object hiding a panel also counts.
    size=(400,max(1,round(400*box.height/box.width)))
    a,b=[im.resize(size,Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(1.3)) for im in (expected,actual)]
    def mass(im):return sum(ImageStat.Stat(im).sum)
    ink=mass(ImageChops.invert(a))
    require(ink>0,"blank source panel")
    relative=mass(ImageChops.difference(a,b))/ink
    require(relative<=.22,"rendered panel differs from source; inspect occlusion, clipping or image effects")
    return dict(box_pt=list(box),relative_pixel_error=relative)

def main(src,plan,out):
    require(src.resolve()!=out.resolve() and out.suffix.lower()==".pptx","write a separate PPTX")
    spec=json.loads(plan.read_text());deck=Presentation(src);jobs=spec["panels"]
    require(jobs and len(deck.slides)==spec["total"],"count or panel plan mismatch")
    inputs={src.resolve(),plan.resolve(),*((plan.parent/op["source"]["file"]).resolve() for op in jobs)}
    outputs={out.resolve(),out.with_suffix(".pdf").resolve(),out.with_suffix(".panels.json").resolve()}
    require(not inputs&outputs,"outputs would overwrite source material")
    original=[inventory(s) for s in deck.slides];allowed={};records=[];seen=set()
    for op in jobs:
        i=op["page"];key=op["shape_id"]
        require(1<=i<=len(deck.slides) and i not in spec.get("locked",[]) and (i,key) not in seen,"invalid, locked or repeated target")
        seen.add((i,key));slide=deck.slides[i-1];shape=select(slide,key)
        png,digest,dim=extract(plan.parent,op["source"])
        swap(slide,shape,png,dim,op)
        cap=op["caption"];caption=select(slide,cap["shape_id"])
        wording(caption.text_frame,cap)
        require(contains(cap["new"],op["citation"]) and contains(op["source"]["quote"],op["citation"]),"caption citation differs from source excerpt")
        changed=allowed.setdefault(i,set());changed.update([str(key),str(cap["shape_id"])])
        if "notes" in op:
            require(slide.has_notes_slide,"missing existing notes")
            wording(slide.notes_slide.notes_text_frame,op["notes"]);changed.add("@notes")
        else:require(op.get("keep_notes_reason","").strip(),"update notes or explain why preserved")
        records.append(dict(edit=op,source_sha256=digest,embedded_sha256=sha(png),source_pixels=dim))
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        t=Path(tmp);draft=t/"draft.pptx";deck.save(draft);saved=Presentation(draft)
        before=render(src,t/"before");after=render(draft,t/"after")
        with fitz.open(before) as a,fitz.open(after) as b:
            require(len(a)==len(b)==len(saved.slides),"rendered page count differs")
            locked=[]
            for i,sl in enumerate(saved.slides,1):
                old=original[i-1];new=inventory(sl)
                delta={k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}
                require(delta<=allowed.get(i,set()),"unexpected native object change on page "+str(i))
                if i not in allowed:
                    x,y=raster(a[i-1]),raster(b[i-1])
                    require(x.size==y.size and ImageChops.difference(x,y).getbbox() is None,"unrequested rendered page change")
                    locked.append(i)
            for row in records:
                op=row["edit"];i=op["page"];sl=saved.slides[i-1];pg=b[i-1]
                shape=select(sl,op["shape_id"]);png=shape.image.blob
                require(sha(png)==row["embedded_sha256"],"saved picture changed")
                row.update(compare(pg,saved,shape,png))
                cap=select(sl,op["caption"]["shape_id"])
                sx,sy=pg.rect.width/saved.slide_width,pg.rect.height/saved.slide_height
                region=fitz.Rect(cap.left*sx-1,cap.top*sy-1,(cap.left+cap.width)*sx+1,(cap.top+cap.height)*sy+1)
                require(norm(op["caption"]["new"]) in norm(pg.get_text(clip=region)),"caption absent or outside its rendered slot")
                if "notes" in op:require(op["notes"]["new"] in sl.notes_slide.notes_text_frame.text,"notes lost")
        report=dict(original_sha256=sha(src.read_bytes()),final_sha256=sha(draft.read_bytes()),unchanged_pages=locked,panels=records)
        out.with_suffix(".panels.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
        os.replace(after,out.with_suffix(".pdf"));os.replace(draft,out)
if __name__=="__main__":
    if sys.argv[1:2]==["--inspect"]:inspect(sys.argv[2],sys.argv[3],int(sys.argv[4]))
    else:main(*map(Path,sys.argv[1:]))
