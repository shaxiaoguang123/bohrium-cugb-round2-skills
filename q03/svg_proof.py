"""Export the final SVG itself and compare named elements to the source SVG."""
import argparse,base64,hashlib,json,math,re,shutil,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image, ImageChops, ImageDraw

def inventory(path):
    data={}
    for node in ET.parse(path).iter():
        key=node.get("id")
        if key:
            if key in data:raise ValueError("duplicate id "+key)
            data[key]=hashlib.sha256(ET.canonicalize(ET.tostring(node,encoding="unicode")).encode()).hexdigest()
    return data

def browser_pdf(svg,pdf,tree):
    from playwright.sync_api import sync_playwright
    units={"":1,"px":1,"pt":96/72,"pc":16,"mm":96/25.4,"cm":96/2.54,"in":96}
    def dimension(key,index):
        value=tree.get(key,"")
        m=re.fullmatch(r"([0-9]*\.?[0-9]+)(px|pt|pc|mm|cm|in)?",value)
        if m:return float(m[1])*units[m[2] or ""]
        if not value or value.endswith("%"):
            box=re.split(r"[\s,]+",tree.get("viewBox","").strip())
            if len(box)==4:return float(box[index])
        raise ValueError("give an explicit SVG page size or viewBox")
    w,h=dimension("width",2),dimension("height",3)
    if not all(math.isfinite(v) and v>0 for v in (w,h)):raise ValueError("invalid SVG dimensions")
    for node in tree.iter():
        if node.tag.split("}")[-1]=="image":
            href=node.get("href") or node.get("{http://www.w3.org/1999/xlink}href","")
            if href and not href.startswith(("data:","#")):raise ValueError("embed supplied image resources before browser export")
    uri="data:image/svg+xml;base64,"+base64.b64encode(svg.read_bytes()).decode()
    with sync_playwright() as pw:
        opts={}
        if not Path(pw.chromium.executable_path).exists():
            binary=next((p for k in ("chromium","chromium-browser","google-chrome") if (p:=shutil.which(k))),None)
            opts={"executable_path":binary} if binary else {"channel":"chrome"}
        browser=pw.chromium.launch(headless=True,**opts)
        page=browser.new_page(java_script_enabled=False)
        page.route("**/*",lambda route:route.abort())
        page.set_content(f'<style>@page{{size:{w}px {h}px;margin:0}}*{{margin:0;padding:0}}img{{display:block;width:{w}px;height:{h}px}}</style><img src="{uri}">',wait_until="load")
        if not page.locator("img").evaluate("im => im.complete && im.naturalWidth > 0"):raise ValueError("browser did not decode final SVG")
        page.pdf(path=str(pdf),prefer_css_page_size=True,print_background=True)
        browser.close()

def render(svg,pdf,png,dpi):
    tree=ET.parse(svg).getroot()
    advanced=any(el.tag.split("}")[-1] in {"marker","pattern","filter","mask"} for el in tree.iter())
    if shutil.which("inkscape"):
        engine="Inkscape"
        subprocess.run(["inkscape",str(svg),"--export-type=pdf","--export-filename="+str(pdf)],check=True)
    elif advanced:
        # The basic MuPDF SVG importer may silently drop arrowheads or paint patterned cells black.
        engine="Chromium"
        try:browser_pdf(svg,pdf,tree)
        except ImportError as exc:raise RuntimeError("SVG contains markers/patterns/masks; use Inkscape or install Playwright with Chromium") from exc
    else:
        try:
            import cairosvg
            engine="CairoSVG";cairosvg.svg2pdf(url=str(svg),write_to=str(pdf))
        except ImportError:
            import fitz
            engine="MuPDF"
            with fitz.open(svg) as doc:pdf.write_bytes(doc.convert_to_pdf())
    subprocess.run(["pdftoppm","-f","1","-l","1","-singlefile","-r",str(dpi),"-png",str(pdf),str(png.with_suffix(""))],check=True)
    with Image.open(png) as im:
        im.load()
        white=Image.new("RGB",im.size,"white")
        ink=ImageChops.difference(im.convert("RGB"),white).getbbox()
        if not ink:raise ValueError("blank rendering")
        return dict(renderer=engine,pixels=list(im.size),ink_bounds=ink)

def inspect_regions(old,new,delta,plan,out):
    """Measure rendered changes in workorder regions, including inherited/shared effects."""
    if not isinstance(plan,list) or not plan:raise ValueError("give at least one expected change")
    w,h=delta.size
    mask=ImageChops.lighter(ImageChops.lighter(delta.getchannel(0),delta.getchannel(1)),delta.getchannel(2)).point(lambda v:255 if v else 0)
    outside=mask.copy()
    reports=[]
    for i,item in enumerate(plan,1):
        label=item["target"]
        x,y,r,b=item["box"]
        if not label.strip() or not (0<=x<r<=1 and 0<=y<b<=1):
            raise ValueError("target and normalized left, top, right, bottom required")
        box=(math.floor(w*x),math.floor(h*y),math.ceil(w*r),math.ceil(h*b))
        count=mask.crop(box).histogram()[255]
        outside.paste(0,box)
        name="region-%02d.png"%i
        width,height=box[2]-box[0],box[3]-box[1]
        sheet=Image.new("RGB",(3*width+4,height+20),"white")
        pen=ImageDraw.Draw(sheet)
        for j,(title,im) in enumerate(zip(("Before","After","Delta"),(old,new,delta))):
            left=j*(width+2)
            pen.text((left,1),title,fill="black")
            sheet.paste(im.crop(box),(left,20))
        sheet.save(out/name)
        reports.append(dict(target=label,box_pixels=box,changed_pixels=count,comparison=name))
    outside.save(out/"outside.png")
    return dict(regions=reports,outside_changed_pixels=outside.histogram()[255],
                outside_bounds=outside.getbbox(),unchanged_targets=[v["target"] for v in reports if not v["changed_pixels"]])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("svg",type=Path);p.add_argument("out",type=Path);p.add_argument("--before",type=Path)
    p.add_argument("--dpi",type=int,default=200);p.add_argument("--protect",action="append",default=[])
    p.add_argument("--regions",type=Path,help="JSON list of expected visible edit areas in full-page fractions; requires --before")
    a=p.parse_args()
    if (a.regions or a.protect) and not a.before:p.error("supply --before for edit checks")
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
                if a.regions:r.update(inspect_regions(i0,i1,delta,json.loads(a.regions.read_text()),before))
            else:r["original_pixels"]=i0.size
    (a.out/"export-check.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    if a.regions and ("regions" not in r or r["outside_changed_pixels"] or r["unchanged_targets"]):
        raise SystemExit("rendered edit scope mismatch; check page size, unchanged targets and outside.png")
    if r.get("protected_changes"):raise SystemExit("protected elements changed")
if __name__=="__main__":main()
