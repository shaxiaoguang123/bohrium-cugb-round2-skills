"""Check a case-specific claim ledger against original sources and the final editable file.
Usage: python evidence.py SOURCE_ROOT claims.json EDITABLE OUTPUT_REPORT.json
"""
import argparse, csv, hashlib, json, re, unicodedata
from decimal import Decimal, DecimalException, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

def norm(text):
    return " ".join(unicodedata.normalize("NFC",str(text)).split())

@lru_cache(maxsize=32)
def keyed(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

@lru_cache(maxsize=32)
def table(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))

@lru_cache(maxsize=64)
def source_text(path,page):
    if path.suffix.lower()==".pdf":
        import subprocess
        if not isinstance(page,int) or page<1:raise ValueError("specify physical PDF page >=1")
        return subprocess.check_output(["pdftotext","-f",str(page),"-l",str(page),str(path),"-"],text=True)
    return path.read_text(encoding="utf-8-sig")

def evidence(path,ref):
    if "pointer" in ref:
        node=keyed(path);pointer=ref["pointer"]
        if pointer and not pointer.startswith("/"):raise ValueError("JSON pointer must start with /")
        for token in pointer.split("/")[1:]:
            key=token.replace("~1","/").replace("~0","~")
            if isinstance(node,list):
                if not re.fullmatch(r"0|[1-9][0-9]*",key):raise ValueError("invalid list index")
                node=node[int(key)]
            else:node=node[key]
        return node if isinstance(node,str) else json.dumps(node,ensure_ascii=False)
    if "record" in ref:
        n=ref["record"]
        if type(n)!=int or n<1:raise ValueError("record 1 means first data row after header")
        return table(path)[n-1][ref["column"]]
    return source_text(path,ref.get("page"))

def matches(fragment,text):
    """Require complete numerical tokens on both sides of a quoted fragment."""
    query=norm(fragment)
    if not query:return False
    full=norm(text)
    numeric=r"[+＋−-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:[.][0-9]+)?(?:[eE][+−-]?[0-9]+)?|[+−-]?[.][0-9]+(?:[eE][+-]?[0-9]+)?"
    spans=[m.span() for m in re.finditer(numeric,full)]
    for hit in re.finditer(re.escape(query),full):
        if not any(start<hit.start()<end or start<hit.end()<end for start,end in spans):
            return True
    return False

def operand(root,ref):
    path=(root/ref["file"]).resolve()
    if not path.is_relative_to(root):raise ValueError("operand outside source root")
    if "record" not in ref and "pointer" not in ref:raise ValueError("use a scalar JSON pointer or CSV record and column")
    raw=evidence(path,ref)
    if "record" in ref:
        row=table(path)[ref["record"]-1]
        for key,value in ref.get("where",{}).items():
            if norm(row[key])!=norm(value):raise ValueError("condition mismatch at "+key)
        if "unit_column" in ref and norm(row[ref["unit_column"]])!=ref["unit"]:
            raise ValueError("unit differs from source")
    elif "unit_pointer" in ref and evidence(path,{"pointer":ref["unit_pointer"]})!=ref["unit"]:
        raise ValueError("unit differs from source")
    number=Decimal(norm(raw).replace("−","-"))
    if not number.is_finite():raise ValueError("nonfinite operand")
    return number

def derived_check(root,calc,actual):
    a,b=calc["value"],calc["reference"]
    if not a["unit"] or a["unit"]!=b["unit"]:raise ValueError("convert to comparable units first")
    x,y=operand(root,a),operand(root,b)
    op=calc["operation"]
    if op=="difference":
        if a["unit"]=="%":raise ValueError("use percentage_points or an explicit relative change for percentage inputs")
        result=x-y;unit=a["unit"]
    elif op=="percentage_points":
        if a["unit"]!="%":raise ValueError("percentage_points requires inputs expressed as percent numbers")
        result=x-y;unit="pp"
    elif op in ("ratio","relative_percent","relative_decrease_percent"):
        if not y:raise ValueError("zero reference; relative change undefined")
        if op=="ratio":result=x/y;unit="ratio"
        else:
            result=100*((x-y) if op=="relative_percent" else (y-x))/y
            unit="%"
    else:raise ValueError("unknown derived operation "+op)
    places=calc["places"]
    if type(places)!=int or not 0<=places<=12:raise ValueError("declare display precision from 0 to 12")
    rounded=result.quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)
    if rounded==0:rounded=abs(rounded)
    template=calc["label_template"]
    if template.count("{value}")!=1 or not template.replace("{value}","").strip():
        raise ValueError("label_template needs a value slot and its surrounding units or claim")
    if unit=="%" and "%" not in template:raise ValueError("percent label must show %")
    if op=="percentage_points" and not any(t in template.casefold() for t in ("pp","百分点","percentage point")):
        raise ValueError("label must identify percentage points")
    label=template.replace("{value}",format(rounded,"f"))
    found=matches(label.replace("−","-"),actual.replace("−","-"))
    return dict(operation=op,value=str(x),reference=str(y),unit=unit,unrounded=str(result),
                display=label,display_found=found)

def ppt_text(shapes):
    chunks=[]
    for sh in shapes:
        if sh.has_text_frame:chunks.append(sh.text)
        if sh.has_table:chunks.extend(c.text for c in sh.table.iter_cells())
        if sh.has_chart:
            for series in sh.chart.series:chunks.extend([str(series.name),*(str(v) for v in series.values)])
        if hasattr(sh,"shapes"):chunks.append(ppt_text(sh.shapes))
    return "\n".join(chunks)

def audit(root,claims,editable):
    if not claims:raise ValueError("empty claim ledger")
    if editable.suffix.lower()==".svg":
        doc=ET.parse(editable);elems={}
        for node in doc.iter():
            elem_id=node.get("id")
            if elem_id:
                if elem_id in elems:raise ValueError("duplicate SVG ID "+elem_id)
                elems[elem_id]=node
        deck=None
    else:
        from pptx import Presentation
        deck=Presentation(editable)
    checks=[];ids=set()
    for c in claims:
        key=c["id"]
        if key in ids:raise ValueError("duplicate claim "+key)
        ids.add(key);issues=[];ref=c["source"];target=c["target"];actual=""
        path=(root/ref["file"]).resolve()
        if not path.is_relative_to(root):raise ValueError("source outside the declared source root")
        try:
            excerpt=norm(evidence(path,ref));requested=norm(ref["quote"])
            if not matches(requested,excerpt):issues.append("source quote missing at declared locator")
        except (KeyError,IndexError,OSError,ValueError,TypeError) as e:issues.append("source unreadable: "+str(e))
        if deck is None:
            node=elems.get(target["id"])
            if node is None:issues.append("SVG target not found")
            else:actual=" ".join(node.itertext())
        else:
            n=target["page"]
            if type(n)!=int or not 1<=n<=len(deck.slides):issues.append("missing slide")
            else:
                sl=deck.slides[n-1]
                sh=[x for x in sl.shapes if x.shape_id==target["shape_id"]] if "shape_id" in target else sl.shapes
                if "shape_id" in target and not sh:issues.append("missing shape")
                actual=ppt_text(sh)
        if target.get("text") and not matches(target["text"],actual):issues.append("visible text differs from claim ledger")
        result=dict(c)
        if "calculation" in c:
            try:
                result["recomputed"]=derived_check(root,c["calculation"],actual)
                if not result["recomputed"]["display_found"]:issues.append("display differs from independently recomputed claim")
            except (KeyError,IndexError,ValueError,OSError,TypeError,DecimalException) as err:
                issues.append("derived claim unresolved: "+str(err))
        checks.append(dict(result,locator_check="review" if issues else "located",issues=issues))
    return {"artifact":editable.name,"artifact_sha256":hashlib.sha256(editable.read_bytes()).hexdigest(),"claims":checks,
            "review_ids":[r["id"] for r in checks if r["issues"]]}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("sources",type=Path);p.add_argument("claims",type=Path);p.add_argument("file",type=Path);p.add_argument("report",type=Path);a=p.parse_args()
    report=audit(a.sources.resolve(),keyed(a.claims),a.file)
    a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    if report["review_ids"]:raise SystemExit("review "+", ".join(report["review_ids"]))
