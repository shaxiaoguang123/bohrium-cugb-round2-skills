"""Repair named routes on the supplied SVG and measure their rendered endpoints."""
from pathlib import Path
import base64, hashlib, json, math, re, shutil
from lxml import etree as E
from evidence import evidence,norm

# Read browser geometry after all parent transforms. Return only numbers and marker IDs.
MEASURE=r"""spec=>{
 const get=id=>{const n=document.getElementById(id);
   if(!n||!n.getScreenCTM||!n.getScreenCTM()||!n.getClientRects().length)throw Error('missing or hidden '+id);
   for(let p=n;p&&p.nodeType===1;p=p.parentNode){
     const s=getComputedStyle(p);
     if(s.display==='none'||s.visibility!=='visible'||Number(s.opacity)===0)throw Error('invisible '+id);
   }
   return n;
 };
 const line=get(spec.id),root=document.documentElement,style=getComputedStyle(line);
 if(style.stroke==='none'||parseFloat(style.strokeWidth)<=0||Number(style.strokeOpacity)===0)throw Error('unpainted route');
 const xy=p=>[p.x,p.y],world=n=>root.getScreenCTM().inverse().multiply(n.getScreenCTM());
 const local=world(line).inverse();
 const port=ref=>{
   const n=get(ref.id),b=n.getBBox(),[u,v]=ref.anchor||[.5,.5];
   return xy(new DOMPoint(b.x+u*b.width,b.y+v*b.height).matrixTransform(world(n)));
 };
 const points=[port(spec.from),...(spec.via||[]),port(spec.to)];
 const actual=[0,line.getTotalLength()].map(t=>xy(line.getPointAtLength(t).matrixTransform(world(line))));
 const marker=value=>value==='none'?null:value.split('#').pop().replace(/["')]+$/,'');
 return {points,local:points.map(([x,y])=>xy(new DOMPoint(x,y).matrixTransform(local))),
         actual,markers:[marker(style.markerStart),marker(style.markerMid),marker(style.markerEnd)]};
}"""

def measure(page,doc,spec):
    data=base64.b64encode(E.tostring(doc.getroot())).decode()
    page.goto("data:image/svg+xml;base64,"+data)
    return page.evaluate(MEASURE,spec)

def pair(p):
    return isinstance(p,list) and len(p)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in p)

def repair(doc,lookup,orders,base):
    from playwright.sync_api import sync_playwright
    if len({o["id"] for o in orders})!=len(orders):raise ValueError("duplicate route")
    records=[]
    with sync_playwright() as pw:
        opts={}
        if not Path(pw.chromium.executable_path).exists():
            binary=next((p for k in ("chromium","chromium-browser","google-chrome") if (p:=shutil.which(k))),None)
            opts={"executable_path":binary} if binary else {"channel":"chrome"}
        browser=pw.chromium.launch(headless=True,**opts)
        page=browser.new_page(java_script_enabled=False)
        page.route("**/*",lambda route:route.abort())
        for op in orders:
            ref=op["citation"];path=base/ref["file"]
            if not norm(ref["quote"]) or norm(ref["quote"]) not in norm(evidence(path,ref)):
                raise ValueError("missing source excerpt at stated location")
            if ref.get("check_ports"):
                record=json.loads(evidence(path,ref))
                direction="reported" if op["arrow"] is not None else "unknown"
                if any(record.get(side)!=op[side]["id"] for side in ("from","to")) or record.get("direction")!=direction:
                    raise ValueError("source port or direction mismatch")
            for side in ("from","to"):
                anchor=op[side].get("anchor",[.5,.5])
                if not pair(anchor) or any(x<0 or x>1 for x in anchor):raise ValueError("invalid port anchor")
            if op["from"]["id"]==op["to"]["id"]:raise ValueError("name two distinct port objects")
            if not all(pair(p) for p in op.get("via",[])):raise ValueError("invalid drawing bend")
            node=lookup[op["id"]];kind=E.QName(node).localname
            fields={"line":["x1","y1","x2","y2"],"polyline":["points"],"path":["d"]}.get(kind)
            if not fields or {k:node.get(k) for k in fields}!=op["old"]:raise ValueError("stale or unsupported route geometry")
            if kind=="path" and (len(re.findall("[Mm]",node.get("d","")))!=1 or re.search(r"[^MmLlHhVvEe0-9.,+\s-]",node.get("d",""))):
                raise ValueError("only single open straight-segment paths may be rerouted")
            before=measure(page,doc,op)
            if before["markers"]!=op["old_markers"]:raise ValueError("stale computed markers")
            points=before["local"]
            if not all(pair(p) for p in points) or any(math.dist(a,b)<1e-7 for a,b in zip(points,points[1:])):
                raise ValueError("degenerate route")
            fmt=lambda p:" ".join(format(x,".12g") for x in p)
            if kind=="line":
                if len(points)!=2:raise ValueError("line cannot take bends")
                for k,x in zip(fields,fmt(points[0]).split()+fmt(points[1]).split()):node.set(k,x)
            else:
                node.set(fields[0],("M"+" L".join(map(fmt,points))) if kind=="path" else " ".join(map(fmt,points)))
            marker=op["arrow"]
            if marker is not None:
                if not re.fullmatch(r"[\w.-]+",marker) or marker not in lookup or E.QName(lookup[marker]).localname!="marker":
                    raise ValueError("supply an existing arrow marker or null")
            style=node.get("style","")
            if any(t in style for t in ("!","/*",chr(34),chr(39),chr(92))):
                raise ValueError("review complex inline CSS manually")
            style=";".join(d for d in style.split(";") if d.partition(":")[0].strip().lower()
                           not in {"marker","marker-start","marker-mid","marker-end"})
            # Preserve unrelated declarations. End-of-style overrides presentation attributes.
            for k,v in [("marker-start","none"),("marker-mid","none"),("marker-end","url(#"+marker+")" if marker else "none")]:
                node.set(k,v);style+=";"+k+":"+v
            node.set("style",style.lstrip(";"))
            records.append(dict(order=op,before=before,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        for r in records:
            op=r["order"];after=measure(page,doc,op);r["after"]=after
            errors=[math.dist(a,b) for a,b in zip(after["actual"],[after["points"][0],after["points"][-1]])]
            if max(errors)>.05 or after["markers"]!=[None,None,op["arrow"]]:
                raise ValueError("rendered route endpoints or arrow mismatch")
            r["endpoint_errors"]=errors
        browser.close()
    return records
