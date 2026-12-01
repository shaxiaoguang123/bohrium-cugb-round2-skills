"""Verify excerpt anchors and crop the actual paper before building a slide deck."""
import json,sys,hashlib,math
from evidence import matches
from pathlib import Path
import fitz
from bisect import bisect_right

def norm(text):return " ".join(text.split()).casefold()
def extract_table(page,grid):
    # Word geometry comes from PyMuPDF in unrotated page coordinates, including on rotated PDFs.
    xs,ys=grid["columns"],grid["rows"]
    for edges in (xs,ys):
        if len(edges)<3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in edges) or any(a>=b for a,b in zip(edges,edges[1:])):
            raise ValueError("provide increasing finite table edges, including header and at least one data row")
    whole=fitz.Rect(xs[0],ys[0],xs[-1],ys[-1])
    if not (page.rect*page.derotation_matrix).contains(whole):raise ValueError("table outside original page")
    blanks={tuple(pair) for pair in grid.get("blank_cells",[])}
    cells=[[[] for _ in xs[1:]] for _ in ys[1:]]
    for word in page.get_text("words"):
        box=fitz.Rect(word[:4]);overlap=box & whole
        if overlap.is_empty or overlap.width<.5 or overlap.height<.5:continue
        j=bisect_right(xs,(box.x0+box.x1)/2)-1;i=bisect_right(ys,(box.y0+box.y1)/2)-1
        if not (0<=i<len(ys)-1 and 0<=j<len(xs)-1):raise ValueError("table boundary clips a word")
        if (box.x0<xs[j]-.5 or box.x1>xs[j+1]+.5 or box.y0<ys[i]-.5 or box.y1>ys[i+1]+.5):
            raise ValueError("table boundary splits a source word; inspect grid or merged header")
        cells[i][j].append(word)
    result=[];anchors=[];observed_blanks=set()
    for i,row in enumerate(cells):
        result.append([])
        for j,words in enumerate(row):
            # PDF content streams can paint the unit before the number on the same line.
            lines=[]
            for word in sorted(words,key=lambda w:((w[1]+w[3])/2,w[0])):
                y=(word[1]+word[3])/2
                if lines:
                    row_y,row_height,line=lines[-1]
                    if abs(y-row_y)<=.45*min(row_height,word[3]-word[1]):
                        line.append(word)
                        continue
                lines.append((y,word[3]-word[1],[word]))
            value=" ".join(w[4] for _,_,line in lines for w in sorted(line,key=lambda w:w[0]))
            if not value:observed_blanks.add((i,j))
            result[-1].append(value)
            anchors.append(dict(row=i,column=j,text=value,box=[xs[j],ys[i],xs[j+1],ys[i+1]]))
    if observed_blanks!=blanks:raise ValueError("unexpected blank cells; inspect the source and declare only verified blanks")
    if not any(v.strip() for row in result[1:] for v in row):raise ValueError("no source data in selected rows")
    return result,anchors

paper,plan,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
spec=json.loads(plan.read_text());assets=[];pages=[];doc=fitz.open(paper)
retained=spec["total"]-len(spec["slides"])
if retained<0:raise ValueError("planned slides exceed requested total")
for i,item in enumerate(spec["slides"],retained+1):
    slide={"layout":item["layout"],"slots":item["slots"],"notes":item["notes"],"pictures":[]}
    if item.get("title_from_claim"):slide["assertion"]=item["claim"]
    evidence=[]
    for j,ref in enumerate(item["evidence"],1):
        number=ref["page"]
        if not isinstance(number,int) or not 1<=number<=len(doc):raise ValueError("invalid physical PDF page")
        page=doc[number-1];q=ref["quote"]
        if not matches(norm(q),norm(page.get_text("text"))):raise ValueError(f"slide {i}: quote not located on PDF page {number}; inspect OCR or correct locator")
        record=dict(ref,slide=i,pdf=paper.name,page_rotation=page.rotation)
        hits=page.search_for(q)
        record["quote_boxes_displayed"]=[list(rect*page.rotation_matrix) for rect in hits]
        if "crop" in ref:
            box=fitz.Rect(ref["crop"])
            if box.is_empty or box.is_infinite or not page.rect.contains(box):raise ValueError(f"slide {i}: crop outside page")
            if "caption_anchor" in ref:
                anchor=ref["caption_anchor"];band=fitz.Rect(anchor["box"]);limit=anchor.get("max_gap_pt",36)
                if band.is_empty or band.is_infinite or not page.rect.contains(band) or not math.isfinite(limit) or limit<0:
                    raise ValueError(f"slide {i}: invalid displayed caption region or allowed gap")
                text=page.get_textbox(band*page.derotation_matrix)
                if not matches(norm(anchor["text"]),norm(text)):
                    raise ValueError(f"slide {i}: caption text not found in its declared source region")
                axis=anchor.get("axis","vertical")
                if axis=="vertical":
                    width=min(box.width,band.width)
                    overlap=max(0,min(box.x1,band.x1)-max(box.x0,band.x0))
                    gap=max(0,box.y0-band.y1,band.y0-box.y1)
                elif axis=="horizontal":
                    width=min(box.height,band.height)
                    overlap=max(0,min(box.y1,band.y1)-max(box.y0,band.y0))
                    gap=max(0,box.x0-band.x1,band.x0-box.x1)
                else:raise ValueError("caption axis must be vertical or horizontal")
                if overlap<.5*width or gap>limit:
                    raise ValueError(f"slide {i}: crop and caption refer to different page regions")
                record["verified_caption"]=dict(text=text.strip(),box=list(band),gap_pt=gap,axis=axis,cross_axis_overlap_pt=overlap)
            image=f"slide-{i}-evidence-{j}.png";page.get_pixmap(clip=box,dpi=180,alpha=False).save(out/image)
            slot=ref["place"];slide["pictures"].append(dict(slot,file=image,evidence_id=f"p{i}-ref{j}"))
            if "caption" in ref:slide["pictures"][-1]["caption"]=ref["caption"]
            record.update(asset=image,evidence_id=f"p{i}-ref{j}",asset_sha256=hashlib.sha256((out/image).read_bytes()).hexdigest())
        if "table_grid" in ref:
            if "crop" in ref:raise ValueError("use separate evidence items for a picture and native table")
            grid=ref["table_grid"];matrix,anchors=extract_table(page,grid);eid=f"p{i}-ref{j}"
            widths=[b-a for a,b in zip(grid["columns"],grid["columns"][1:])]
            slide.setdefault("tables",[]).append(dict(slot=grid["slot"],rows=matrix,column_widths=widths,evidence_id=eid))
            record.update(evidence_id=eid,table_cells=anchors,table_coordinates="unrotated PDF points")
        evidence.append(record)
    if not evidence:raise ValueError(f"slide {i} missing paper evidence")
    pages.append(slide);assets.append(dict(slide=i,role=item["role"],claim=item["claim"],evidence=evidence))
(out/"deck-plan.json").write_text(json.dumps({"total":spec["total"],"append":pages},ensure_ascii=False,indent=2))
(out/"paper-map.json").write_text(json.dumps(assets,ensure_ascii=False,indent=2))
