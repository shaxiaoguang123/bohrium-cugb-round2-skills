"""Bind a named SVG schematic to one condition of an actual measurement table."""
import base64,csv,hashlib,re,shutil
from decimal import Decimal,InvalidOperation
from pathlib import Path
from lxml import etree as E

def require(ok,message):
    if not ok:raise ValueError(message)

def number(text):
    try:v=Decimal(str(text))
    except InvalidOperation as exc:raise ValueError("invalid measured value") from exc
    require(v.is_finite(),"nonfinite measurement")
    return v

def bind(doc,lookup,source,base,plan):
    require(hashlib.sha256(source.read_bytes()).hexdigest()==plan["original_sha256"],"original SVG changed; inspect bindings")
    require(plan["basis"].strip(),"identify the source of the category definitions")
    path=base/plan["csv"]
    key=plan["key"];unit=plan.get("unit","");value=plan["value"];scope=plan.get("where",{})
    categorical="categories" in plan
    require(categorical or unit.strip(),"give the display unit")
    require(not (categorical and "bands" in plan),"choose categories or numeric bands")
    columns={key,value,*scope} if categorical else {key,value,plan["unit_column"],*scope}
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f);fields=reader.fieldnames or []
        require(len(set(fields))==len(fields) and columns<=set(fields),"missing or duplicate table columns")
        rows={}
        for i,row in enumerate(reader,1):
            require(None not in row and None not in row.values(),"malformed table record")
            if not all(row[k]==v for k,v in scope.items()):continue
            name=row[key]
            require(name.strip() and name not in rows,"ambiguous entity within condition")
            require(categorical or row[plan["unit_column"]]==unit,"unit mismatch")
            rows[name]=(i,row[value].strip())
    require(rows and set(rows)==set(plan["targets"]),"every selected entity needs explicit targets and a source record")
    bins=plan["categories"] if categorical else plan["bands"]
    missing=plan.get("missing")
    if categorical:
        names=[b["value"] for b in bins]
        require(names and all(x.strip() for x in names) and len(set(names))==len(names),"ambiguous source categories")
        require(not missing or not (set(names)&set(missing["tokens"])),"missing token overlaps a category")
    else:require(bins and "below" not in bins[-1] and all("below" in b for b in bins[:-1]),"end with an open upper band")
    bounds=[] if categorical else [number(b["below"]) for b in bins[:-1]]
    require(all(a<b for a,b in zip(bounds,bounds[1:])),"thresholds must increase")
    levels=bins+([missing] if missing else [])
    require(all(re.fullmatch(r"#[0-9A-Fa-f]{6}",b["color"]) and b["code"].strip() for b in levels),"use explicit colour and visible code")
    require(len({b["color"].lower() for b in levels})==len({b["code"] for b in levels})==len(levels),"ambiguous legend swatches or codes")
    count=[0]*len(levels);paint={};labels={};records=[]
    def mark(target,color,text):
        a,b=target["swatch"],target["text"]
        require(a!=b and not ({a,b}&(paint.keys()|labels.keys())),"reused SVG target")
        shape,label=lookup[a],lookup[b]
        require(E.QName(shape).localname in ("path","rect","circle","ellipse","polygon"),"target an actual painted shape")
        require(E.QName(label).localname in ("text","tspan") and not len(label),"select one editable text leaf")
        style=shape.get("style","")
        require(not any(c in style for c in ("!","/*",chr(34),chr(39),chr(92))),"review complex CSS separately")
        other=[d for d in style.split(";") if d.strip() and d.partition(":")[0].strip().lower()!="fill"]
        shape.set("style",";".join(other+["fill:"+color]));shape.set("fill",color)
        label.text=text;paint[a]=color;labels[b]=text
    for name,targets in plan["targets"].items():
        i,raw=rows[name]
        if missing and raw in missing["tokens"]:
            require(not re.fullmatch(r"[+−-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?",raw),"numeric measurement cannot be a missing token")
            idx=len(bins);shown=missing["label"]
        elif categorical:
            require(raw in names,"unmapped source category")
            idx=names.index(raw);shown=bins[idx].get("label",raw)
            require(shown.strip(),"empty category label")
        else:
            v=number(raw);idx=sum(v>=b for b in bounds);shown=raw+" "+unit
        level=levels[idx];count[idx]+=1
        require(targets,"entity has no visible instance")
        for target in targets:mark(target,level["color"],shown+"  ["+level["code"]+"]")
        records.append(dict(entity=name,record=i,raw=raw,code=level["code"],instances=targets))
    for i,b in enumerate(levels):
        if i==len(bins):meaning=b["label"]
        elif categorical:meaning=b.get("label",b["value"])
        elif len(bins)==1:meaning=unit
        elif i==0:meaning="< "+str(bounds[0])+" "+unit
        elif i==len(bounds):meaning="≥ "+str(bounds[-1])+" "+unit
        else:meaning=str(bounds[i-1])+" ≤ x < "+str(bounds[i])+" "+unit
        mark(b,b["color"],f'[{b["code"]}] {meaning}   (n={count[i]})')
    observed=inspect(doc,paint,labels)
    return dict(plan=plan,csv_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),records=records,
                counts_by_entity=dict(zip([b["code"] for b in levels],count)),labels=labels,computed=observed)

def inspect(doc,paint,labels):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        opts={}
        if not Path(pw.chromium.executable_path).exists():
            binary=next((p for k in ("chromium","chromium-browser","google-chrome") if (p:=shutil.which(k))),None)
            opts={"executable_path":binary} if binary else {"channel":"chrome"}
        browser=pw.chromium.launch(headless=True,**opts)
        page=browser.new_page(java_script_enabled=False)
        page.route("**/*",lambda route:route.abort())
        page.goto("data:image/svg+xml;base64,"+base64.b64encode(E.tostring(doc.getroot())).decode())
        observed=page.evaluate("""ids=>{
          const frame=document.documentElement.getBoundingClientRect();
          return ids.map(id=>{
            const n=document.getElementById(id),s=getComputedStyle(n),r=n.getBoundingClientRect();
            for(let t=n;t&&t.nodeType===1;t=t.parentNode){
              const a=getComputedStyle(t);
              if(a.display==='none'||a.visibility!=='visible'||Number(a.opacity)===0) throw Error('invisible '+id);
            }
            if(!r.width||!r.height||r.left<frame.left-1||r.right>frame.right+1||r.top<frame.top-1||r.bottom>frame.bottom+1||Number(s.fillOpacity)===0||s.fill==='none')throw Error('empty or off-page '+id);
            return {id,fill:s.fill,text:n.textContent,box:[r.left,r.top,r.right,r.bottom]};
          });
        }""",list(paint)+list(labels));browser.close()
    prior=[]
    for item in observed:
        k=item["id"]
        if k in paint:
            rgb=", ".join(str(int(paint[k][i:i+2],16)) for i in (1,3,5))
            require(item["fill"]=="rgb("+rgb+")","computed colour differs from legend for "+k)
        else:
            require(item["text"]==labels[k],"rendered text differs")
            x,y,r,b=item["box"]
            for a,c,d,e in prior:require(min(r,d)<=max(x,a) or min(b,e)<=max(y,c),"mapped labels overlap")
            prior.append(item["box"])
    return observed
