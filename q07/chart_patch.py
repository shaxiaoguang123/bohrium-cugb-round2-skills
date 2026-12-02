"""Update a native category chart by series/category key without rebuilding its workbook."""
from decimal import Decimal, InvalidOperation
from io import BytesIO
import math
import posixpath
from zipfile import ZipFile
from lxml import etree as ET
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter,range_boundaries
from pptx.enum.chart import XL_CHART_TYPE

X="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RID="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

def number(value):
    try:
        result=Decimal(str(value))
        if not result.is_finite() or not math.isfinite(float(result)) or result!=0 and float(result)==0:raise ValueError()
        return result
    except (InvalidOperation,ValueError,OverflowError):
        raise ValueError(f"unsupported non-finite or unrepresentable chart value: {value!r}") from None

def source_cells(reference,count):
    # Use only direct one-dimensional A1 references inside this embedded XLSX.
    sheet,coord=reference.rsplit("!",1)
    if sheet.startswith("'") and sheet.endswith("'"):sheet=sheet[1:-1].replace("''","'")
    if "[" in sheet or "]" in sheet:raise ValueError("external workbook range")
    c,r,c2,r2=range_boundaries(coord.replace("$",""))
    if None in (c,r,c2,r2) or not (1<=c<=c2<=16384 and 1<=r<=r2<=1048576) or (c!=c2 and r!=r2) or (c2-c+1)*(r2-r+1)!=count:
        raise ValueError("unsupported series range: "+reference)
    return [(sheet,get_column_letter(col)+str(row)) for row in range(r,r2+1) for col in range(c,c2+1)]

def cache(ref,kind):
    points=ref.findall("./{*}"+kind+"Cache/{*}pt")
    counts=ref.findall("./{*}"+kind+"Cache/{*}ptCount")
    if len(counts)!=1 or int(counts[0].get("val"))!=len(points) or sorted(int(p.get("idx")) for p in points)!=list(range(len(points))):
        raise ValueError("sparse, duplicate or inconsistent chart cache indices")
    values=[]
    for point in sorted(points,key=lambda p:int(p.get("idx"))):
        v=point.findall("./{*}v")
        if len(v)!=1:raise ValueError("unsupported cache value")
        values.append(v[0])
    fs=ref.findall("./{*}f")
    if len(fs)!=1:raise ValueError("missing chart source formula")
    return list(zip(source_cells(fs[0].text,len(values)),values))

def patch(chart,order,records):
    if len(chart.plots)!=1 or chart.chart_type not in (XL_CHART_TYPE.COLUMN_CLUSTERED,XL_CHART_TYPE.BAR_CLUSTERED,XL_CHART_TYPE.LINE):
        raise ValueError("only simple category charts can be changed here")
    if chart._chartSpace.xpath(".//c:errBars | .//c:trendline | .//c:multiLvlStrRef | .//c:dLbl/c:tx"):
        raise ValueError("derived or custom chart labels/intervals require an explicit update")
    part=chart.part;rid=chart._chartSpace.xlsx_part_rId
    if not rid or set(part.rels)!={rid} or part.rels[rid].is_external:raise ValueError("expected a self-contained chart workbook")
    blob=part.chart_workbook.xlsx_part.blob
    wb=load_workbook(BytesIO(blob),read_only=False,data_only=False)
    series_data={};used=set()
    for series in chart.series:
        ser=series._element;label=series.name
        if not label or label in series_data:raise ValueError("empty or duplicate source series")
        refs=[ser.xpath(x) for x in ("./c:tx/c:strRef","./c:cat/c:strRef","./c:val/c:numRef")]
        if any(len(matches)!=1 for matches in refs):raise ValueError("unsupported literal, date or missing category/series reference")
        names,cats,vals=[cache(matches[0],kind) for matches,kind in zip(refs,("str","str","num"))]
        if len(names)!=1 or len(cats)!=len(vals) or not cats:raise ValueError("inconsistent chart references")
        (sheet,addr),v=names[0]
        if wb[sheet][addr].value!=label or v.text!=label:raise ValueError("series name disagrees with workbook")
        points={}
        for ((cat_sheet,cat_addr),cat_val),((val_sheet,val_addr),val) in zip(cats,vals):
            cat=cat_val.text;cell=wb[val_sheet][val_addr]
            if not cat or cat in points or wb[cat_sheet][cat_addr].value!=cat:raise ValueError("duplicate or stale category keys")
            if (val_sheet,val_addr) in used:raise ValueError("multiple series sharing a value cell require an explicit update")
            if cell.data_type!="n" or number(cell.value)!=number(val.text):raise ValueError("formula, absent or stale workbook value: "+val_addr)
            used.add((val_sheet,val_addr));points[cat]=(val_sheet,val_addr,val)
        series_data[label]=points

    specs=order["series"];labels=[c["label"] for c in specs]
    keys=[row[order["category"]] for _,row in records]
    if not specs or len(labels)!=len(set(labels)) or not set(labels)<=series_data.keys() or len(keys)!=len(set(keys)) or any(not k for k in keys):
        raise ValueError("unknown series or duplicate edit key")
    if order["mode"]=="refresh":
        prior=[dict(label=str(s.name),values=list(s.values)) for s in chart.series]
        if prior!=order["expected_series"] or set(labels)!=set(series_data) or any(set(keys)!=set(series_data[k]) for k in labels):
            raise ValueError("stale source chart or new series/categories; explicitly rebuild separately")
    updates={}
    log=[]
    for n,row in records:
        key=row[order["category"]]
        for spec in specs:
            label=spec["label"]
            if key not in series_data[label]:raise ValueError("category absent from source chart: "+key)
            sheet,addr,val=series_data[label][key]
            old=number(val.text);new=number(row[spec["field"]])
            if order["mode"]=="patch_values" and old!=number(row[spec["old_field"]]):raise ValueError("stale expected value at "+label+"/"+key)
            if old!=new:updates[(sheet,addr)]=(val,str(new))
            log.append(dict(series=label,category=key,csv_record=n,sheet=sheet,cell=addr,old=str(old),new=str(new)))
    if not updates:return log

    before=ZipFile(BytesIO(blob))
    workbook=ET.fromstring(before.read("xl/workbook.xml"))
    rels={r.get("Id"):r for r in ET.fromstring(before.read("xl/_rels/workbook.xml.rels"))}
    paths={}
    for sheet in workbook.findall(".//"+X+"sheet"):
        rel=rels[sheet.get(RID)];target=rel.get("Target")
        if rel.get("TargetMode")=="External":raise ValueError("external worksheet")
        paths[sheet.get("name")]=posixpath.normpath(target.lstrip("/") if target.startswith("/") else "xl/"+target)
    replacements={}
    for sheet in {s for s,_ in updates}:
        path=paths[sheet]
        xml=ET.fromstring(before.read(path))
        cells={cell.get("r"):cell for cell in xml.iter(X+"c")}
        for (sn,addr),(point,new) in updates.items():
            if sn!=sheet:continue
            cell=cells[addr];v=cell.find(X+"v")
            if cell.get("t","n")!="n" or cell.find(X+"f") is not None or v is None or number(v.text)!=number(point.text):
                raise ValueError("workbook cell no longer agrees with chart cache")
            v.text=new;point.text=new
        replacements[path]=ET.tostring(xml,encoding="UTF-8",xml_declaration=True)
    buf=BytesIO()
    with ZipFile(buf,"w") as after:
        after.comment=before.comment
        for info in before.infolist():after.writestr(info,replacements.get(info.filename,before.read(info.filename)))
    before.close()
    part.chart_workbook.update_from_xlsx_blob(buf.getvalue())
    return log
