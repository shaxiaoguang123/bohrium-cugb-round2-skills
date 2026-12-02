"""Measure label ink and missing glyphs using the SVG exporter chosen on this host."""
import math
import shutil
import subprocess
import tempfile
import warnings
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops

from svg_proof import render

NS = "http://www.w3.org/2000/svg"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def measure_labels(labels, family, size):
    lines = list(dict.fromkeys(t for label in labels for t in label.splitlines() if t.strip()))
    if not lines:
        raise ValueError("provide a nonempty label for each node")
    metrics = {}
    engines = set()
    glyph_check = set()
    with tempfile.TemporaryDirectory(prefix="label-proof-") as work:
        work = Path(work)
        for start in range(0, len(lines), 36):
            batch = lines[start:start+36]
            # Generous probe dimensions only. Final node sizes come from actual exported ink.
            left, stride, base = 2*size, 5*size, 3*size
            w = math.ceil(max(len(t) for t in batch)*size*2.5) + 2*left
            h = len(batch)*stride
            svg = ET.Element("svg", xmlns=NS, width=str(w), height=str(h),
                             viewBox=f"0 0 {w} {h}", attrib={"font-family":family})
            for i, line in enumerate(batch):
                text = ET.SubElement(svg, "text", {"x":str(left), "y":str(i*stride+base),
                                                    "font-size":str(size), XML_SPACE:"preserve"})
                ET.SubElement(text, "tspan", {"x":str(left), "y":str(i*stride+base)}).text = line
            src, pdf, png = [work / ("probe."+ext) for ext in ("svg","pdf","png")]
            ET.ElementTree(svg).write(src,encoding="utf-8",xml_declaration=True)
            try:
                info = render(src,pdf,png,144)
            except ValueError as exc:
                if "blank rendering" in str(exc):
                    raise ValueError("labels rendered blank; select an installed font covering the requested text") from exc
                raise
            engines.add(info["renderer"])
            try:
                import fitz
            except ImportError:
                # Rendering itself already succeeded with the selected SVG backend.
                if shutil.which("pdftotext"):
                    extracted = subprocess.check_output(["pdftotext",str(pdf),"-"]).decode("utf-8")
                    if "\ufffd" in extracted or "\x00" in extracted:
                        raise ValueError("PDF contains missing glyphs; select a font covering the requested script")
                glyph_check.add("glyph IDs unavailable; inspect rendered labels")
            else:
                with fitz.open(pdf) as doc:
                    pg = doc[0]
                    traces = pg.get_texttrace()
                    if traces:
                        for span in traces:
                            for char, gid, origin, _ in span["chars"]:
                                if (gid == 0 and not chr(char).isspace()) or char == 0 or (char == 0xfffd and not any(chr(char) in t for t in batch)):
                                    row = min(len(batch)-1,max(0,int(origin[1]*h/pg.rect.height/stride)))
                                    raise ValueError(f"font has a missing glyph in {batch[row]!r}; choose an installed font with this script")
                        glyph_check.add("PDF glyph IDs checked")
                    else:
                        glyph_check.add("PDF text outlined; inspect displayed glyphs")
            with Image.open(png) as rendered:
                page = rendered.convert("L")
                xscale, yscale = page.width / w, page.height / h
                for i, line in enumerate(batch):
                    y0, y1 = round(i*stride*yscale), round((i+1)*stride*yscale)
                    strip = page.crop((0,y0,page.width,y1))
                    ink = ImageChops.invert(strip).point(lambda x: 255 if x>24 else 0).getbbox()
                    if not ink:
                        raise ValueError(f"no ink for {line!r}; choose a font covering this label")
                    if ink[0] == 0 or ink[2] == page.width or ink[1] == 0 or ink[3] == strip.height:
                        raise ValueError(f"text exceeds its measurement region; inspect or split {line!r}")
                    baseline = i*stride+base
                    metrics[line] = (math.floor(ink[0]/xscale-left), math.floor((y0+ink[1])/yscale-baseline),
                                     math.ceil(ink[2]/xscale-left), math.ceil((y0+ink[3])/yscale-baseline))
    for message in sorted(glyph_check):
        if "inspect" in message:
            warnings.warn(message, stacklevel=2)
    return metrics, dict(font_family=family, engines=sorted(engines), glyph_check=sorted(glyph_check))
