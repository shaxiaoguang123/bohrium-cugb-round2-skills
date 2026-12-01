"""Attach source-reported Y intervals to newly created native category charts."""
from io import BytesIO
from math import isfinite
from lxml.etree import SubElement
from pptx.oxml.ns import qn

def attach(chart, definitions, records):
    if not any("interval" in series for series in definitions):
        return []
    from openpyxl import load_workbook
    from openpyxl.utils.cell import get_column_letter, range_boundaries, quote_sheetname
    book=load_workbook(BytesIO(chart.part.chart_workbook.xlsx_part.blob))
    tab=book.create_sheet("Uncertainty");audit=[]
    for idx,(series,definition) in enumerate(zip(chart.series,definitions)):
        config=definition.get("interval")
        if config is None:continue
        if not config.get("kind","").strip():raise ValueError("declare uncertainty meaning (SD, SE or stated CI)")
        ser=series._element
        ref=ser.xpath("./c:val/c:numRef/c:f")[0].text
        sheet,coords=ref.rsplit("!",1);sheet=sheet.strip("'").replace("''","'")
        col,row0,last,row1=range_boundaries(coords.replace("$",""))
        if col!=last or row1-row0+1!=len(records):raise ValueError("chart workbook range differs from CSV records")
        start=idx*4+1
        for off,label in enumerate(["lower endpoint","upper endpoint","minus magnitude","plus magnitude"]):
            tab.cell(1,start+off,f'{definition["label"]} — {config["kind"]}: {label}')
        plus=[];minus=[]
        for pos,(n,r) in enumerate(records):
            y=float(r[definition["field"]]);lo=float(r[config["lower"]]);hi=float(r[config["upper"]])
            if not all(map(isfinite,(lo,hi,y))) or not lo<=y<=hi:raise ValueError(f"interval does not enclose CSV record {n}")
            j=pos+2;tab.cell(j,start,lo);tab.cell(j,start+1,hi)
            centre=f"{quote_sheetname(sheet)}!{get_column_letter(col)}{row0+pos}"
            tab.cell(j,start+2,f"={centre}-{get_column_letter(start)}{j}")
            tab.cell(j,start+3,f"={get_column_letter(start+1)}{j}-{centre}")
            minus.append(y-lo);plus.append(hi-y)
            audit.append(dict(series=definition["label"],record=n,kind=config["kind"],lower=lo,centre=y,upper=hi))
        e=SubElement(ser,qn("c:errBars"))
        # The error bar precedes categories and values in the series content model.
        cat=ser.xpath("./c:cat")[0];cat.addprevious(e)
        for name,value in [("errDir","y"),("errBarType","both"),("errValType","cust")]:
            SubElement(e,qn("c:"+name),val=value)
        for name,values,c in [("plus",plus,start+3),("minus",minus,start+2)]:
            side=SubElement(e,qn("c:"+name));numeric=SubElement(side,qn("c:numRef"))
            letter=get_column_letter(c)
            SubElement(numeric,qn("c:f")).text=f"{quote_sheetname(tab.title)}!${letter}$2:${letter}${len(values)+1}"
            cache=SubElement(numeric,qn("c:numCache"))
            SubElement(cache,qn("c:formatCode")).text="General"
            SubElement(cache,qn("c:ptCount"),val=str(len(values)))
            for pos,value in enumerate(values):
                point=SubElement(cache,qn("c:pt"),idx=str(pos));SubElement(point,qn("c:v")).text=str(value)
    buffer=BytesIO();book.save(buffer);chart.part.chart_workbook.update_from_xlsx_blob(buffer.getvalue())
    return audit
