"""Check directed SVG connectors against source-defined ports in root viewBox units."""
import base64
import json
import math
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

src, plan, report = map(Path, sys.argv[1:])
edges = json.loads(plan.read_text())
if not edges or len({e["id"] for e in edges}) != len(edges):
    raise ValueError("specify distinct connector IDs")
for e in edges:
    if not e.get("source") or not math.isfinite(e["tolerance"]) or e["tolerance"] < 0:
        raise ValueError("declare source and nonnegative tolerance in viewBox units")
    for port in (e["from"], e["to"]):
        if len(port["anchor"]) != 2 or not all(0 <= v <= 1 for v in port["anchor"]):
            raise ValueError("anchor is a fraction of the object's local bounding box")

measure = r"""edges => {
  const svg = document.documentElement;
  const rootInv = svg.getScreenCTM().inverse();
  const lookup = id => {
    const hits = document.querySelectorAll('#'+CSS.escape(id));
    if (hits.length !== 1) throw Error('missing or ambiguous ID: '+id);
    return hits[0];
  };
  function rootPoint(el,p) {
    const pt = new DOMPoint(p.x,p.y).matrixTransform(el.getScreenCTM()).matrixTransform(rootInv);
    if (!Number.isFinite(pt.x) || !Number.isFinite(pt.y)) throw Error('invalid geometry');
    return [pt.x,pt.y];
  }
  function portPoint(port) {
    const el=lookup(port.id), box=el.getBBox(), [u,v]=port.anchor;
    if (!box.width || !box.height) throw Error('port object must have an area: '+port.id);
    return rootPoint(el,{x:box.x+u*box.width, y:box.y+v*box.height});
  }
  return edges.map(e => {
    const line=lookup(e.id), length=line.getTotalLength();
    if (!(length>0)) throw Error('empty connector '+e.id);
    const ends=[rootPoint(line,line.getPointAtLength(0)),rootPoint(line,line.getPointAtLength(length))];
    const css=getComputedStyle(line), markers=[css.markerStart,css.markerEnd];
    const heads=markers.map(v => v!=='none');
    const issues=[];
    let distances=null, marker=null;
    if (heads[0]===heads[1]) issues.push('expected exactly one arrow marker');
    else {
      const markerURL=markers[heads[0]?0:1].match(/url\(["']?(.*?)["']?\)$/);
      if (markerURL) marker=decodeURIComponent(new URL(markerURL[1],document.baseURI).hash.slice(1));
      if (!marker || lookup(marker).localName!=='marker' || marker!==e.marker)
        issues.push('marker differs from verified source legend');
      if (heads[0]) ends.reverse();
      const ports=[portPoint(e.from),portPoint(e.to)];
      distances=ends.map((p,i)=>Math.hypot(p[0]-ports[i][0],p[1]-ports[i][1]));
      if (distances.some(v=>v>e.tolerance)) issues.push('connector does not land on the declared ports in the declared direction');
    }
    return {id:e.id,source:e.source,from:e.from,to:e.to,ends,distances,marker,issues};
  });
}"""
with sync_playwright() as pw:
    executable = Path(pw.chromium.executable_path)
    opts = {}
    if not executable.exists():
        installed = next((p for name in ("chromium","chromium-browser","google-chrome") if (p:=shutil.which(name))),None)
        opts = {"executable_path":installed} if installed else {"channel":"chrome"}
    browser = pw.chromium.launch(headless=True, **opts)
    page = browser.new_page(java_script_enabled=False)
    page.route("**/*",lambda route:route.abort())
    page.goto("data:image/svg+xml;base64," + base64.b64encode(src.read_bytes()).decode())
    rows = page.evaluate(measure,edges)
    browser.close()
report.write_text(json.dumps(rows,ensure_ascii=False,indent=2))
if any(r["issues"] for r in rows):
    raise SystemExit("source-defined arrow direction, marker or landing point differs")
