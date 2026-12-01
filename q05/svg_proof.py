"""Export the final SVG itself and compare named elements to the source SVG."""
import argparse,hashlib,json,math,shutil,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image, ImageChops

def inventory(path):
    data={}
    for node in ET.parse(path).iter():
        key=node.get("id")
        if key:
            if key in data:raise ValueError("duplicate id "+key)
            data[key]=hashlib.sha256(ET.canonicalize(ET.tostring(node,encoding="unicode")).encode()).hexdigest()
    return data

def render(svg,pdf,png,dpi):
    if shutil.which("inkscape"):
        subprocess.run(["inkscape",str(svg),"--export-type=pdf","--export-filename="+str(pdf)],check=True)
    else:
        try:
            import cairosvg
            cairosvg.svg2pdf(url=str(svg),write_to=str(pdf))
        except ImportError:
            import fitz
            with fitz.open(svg) as doc:pdf.write_bytes(doc.convert_to_pdf())
    subprocess.run(["pdftoppm","-f","1","-l","1","-singlefile","-r",str(dpi),"-png",str(pdf),str(png.with_suffix(""))],check=True)
    with Image.open(png) as im:
        im.load()
        white=Image.new("RGB",im.size,"white")
        ink=ImageChops.difference(im.convert("RGB"),white).getbbox()
        if not ink:raise ValueError("blank rendering")
        return dict(pixels=list(im.size),ink_bounds=ink)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("svg",type=Path);p.add_argument("out",type=Path);p.add_argument("--before",type=Path)
    p.add_argument("--dpi",type=int,default=200);p.add_argument("--protect",action="append",default=[])
    a=p.parse_args()
    if a.dpi<=0:p.error("positive DPI required")
    a.out.mkdir(parents=True,exist_ok=True)
    current=inventory(a.svg);svgname=a.svg.stem
    png=a.out/(svgname+".png");pdf=a.out/(svgname+".pdf")
    r=dict(source=str(a.svg),sha256=hashlib.sha256(a.svg.read_bytes()).hexdigest(),dpi=a.dpi,editable_ids=sorted(current))
    r.update(render(a.svg,pdf,png,a.dpi))
    if a.before:
        old=inventory(a.before)
        r.update(added=sorted(current.keys()-old.keys()),removed=sorted(old.keys()-current.keys()),
                 modified=sorted(k for k in current.keys()&old.keys() if current[k]!=old[k]))
        protected=[k for k in a.protect if k not in old or current.get(k)!=old[k]]
        r["protected_changes"]=protected
        before=a.out/"reference-render";before.mkdir(exist_ok=True)
        render(a.before,before/"before.pdf",before/"before.png",a.dpi)
        with Image.open(before/"before.png") as i0,Image.open(png) as i1:
            if i0.size==i1.size:
                delta=ImageChops.difference(i0.convert("RGB"),i1.convert("RGB"))
                r["changed_pixel_bounds"]=delta.getbbox();delta.save(before/"difference.png")
            else:r["original_pixels"]=i0.size
    (a.out/"export-check.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    if r.get("protected_changes"):raise SystemExit("protected elements changed")
if __name__=="__main__":main()
