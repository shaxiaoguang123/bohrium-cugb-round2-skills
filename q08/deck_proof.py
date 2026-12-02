"""Render the actual deck, audit each native slide and compare protected pages."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
import fitz
from PIL import Image, ImageChops,ImageOps,ImageDraw
from pptx import Presentation

def render(src,folder,include_hidden=True):
    folder.mkdir(exist_ok=True,parents=True)
    options={"ExportHiddenSlides":{"type":"boolean","value":"true" if include_hidden else "false"}}
    export_filter="pdf:impress_pdf_Export:"+json.dumps(options,separators=(",",":"))
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run(["soffice","-env:UserInstallation="+Path(prof).as_uri(),"--headless","--convert-to",export_filter,"--outdir",str(folder),str(src)],check=True,timeout=180)
    p=folder/(src.stem+".pdf")
    if not p.exists():raise ValueError("PDF export missing")
    return p

def snap(slide):
    return {"hidden":slide._element.get("show","1") in ("0","false"), "layout":slide.slide_layout.name,"master":str(slide.slide_layout.slide_master.part.partname),
            "notes":slide.notes_slide.notes_text_frame.text if slide.has_notes_slide and slide.notes_slide.notes_text_frame else "",
            "objects":[{"id":s.shape_id,"name":s.name,"bounds":[s.left,s.top,s.width,s.height],"type":str(s.shape_type),
                        "text":s.text if s.has_text_frame else None,"table":s.has_table,"chart":s.has_chart} for s in slide.shapes]}
def raster(page):
    pix=page.get_pixmap(matrix=fitz.Matrix(1.2,1.2),colorspace=fitz.csRGB,alpha=False)
    return Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
def main():
    p=argparse.ArgumentParser();p.add_argument("deck",type=Path);p.add_argument("out",type=Path);p.add_argument("--before",type=Path)
    p.add_argument("--locked",nargs="*",default=[],type=int)
    p.add_argument("--show-pdf",action="store_true",help="also export only slides that appear during the main presentation");a=p.parse_args()
    prs=Presentation(a.deck);a.out.mkdir(parents=True,exist_ok=True)
    if any(not 1<=i<=len(prs.slides) for i in a.locked):p.error("bad locked page")
    if a.locked and not a.before:p.error("locked pages require a reference")
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp);pfile=render(a.deck,work/"current");pdf=fitz.open(pfile)
        if len(pdf)!=len(prs.slides):raise ValueError("rendered and native page counts differ")
        original=Presentation(a.before) if a.before else None
        oldpdf=fitz.open(render(a.before,work/"original")) if a.before else None
        result=[];failed=[]
        for i,(pg,sl) in enumerate(zip(pdf,prs.slides),1):
            native=snap(sl);im=raster(pg);im.save(a.out/f"page-{i:02d}.png")
            off=[]
            for obj in native["objects"]:
                l,t,w,h=obj["bounds"]
                if None not in (l,t,w,h) and (l<0 or t<0 or l+w>prs.slide_width+12700 or t+h>prs.slide_height+12700):off.append(obj["id"])
            row=dict(native,page=i,pdf_text=pg.get_text(),off_canvas_candidates=off)
            if oldpdf and i<=len(oldpdf):
                prev=raster(oldpdf[i-1]);bbox=ImageChops.difference(prev,im).getbbox() if prev.size==im.size else "size changed"
                row.update(pixel_diff_bounds=bbox,native_changed=snap(original.slides[i-1])!=native)
                if i in a.locked and (row["native_changed"] or bbox):failed.append(i)
            elif i in a.locked:failed.append(i)
            result.append(row)
        (a.out/(a.deck.stem+".pdf")).write_bytes(pfile.read_bytes())
        visible=[row["page"] for row in result if not row["hidden"]]
        audit={"sha256":hashlib.sha256(a.deck.read_bytes()).hexdigest(),"slides":result,"locked_changed":failed,
               "review_pdf":a.deck.stem+".pdf","review_physical_pages":list(range(1,len(prs.slides)+1)),
               "show_physical_pages":visible}
        if a.show_pdf:
            if not visible:raise ValueError("no visible slides in presentation")
            show=render(a.deck,work/"show",include_hidden=False)
            with fitz.open(show) as doc:
                if len(doc)!=len(visible):raise ValueError("projected PDF differs from the visible native sequence")
            dest=a.out/(a.deck.stem+"-show.pdf");dest.write_bytes(show.read_bytes());audit["show_pdf"]=dest.name
        (a.out/"render-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
        if oldpdf:oldpdf.close()
        pdf.close()
        if failed:raise SystemExit(f"protected pages changed: {failed}")
if __name__=="__main__":main()
