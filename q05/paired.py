"""Draw the primary result from matched measurement units, preserving exclusions."""
import csv
import hashlib
import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from matplotlib.transforms import Bbox

def draw_paired(fig, parent, claim_artist, series, directory, font_pt):
    cfg=series["paired"];contrast=series["contrast"]
    left,right=contrast["reference"],contrast["target"];unit=contrast["unit"].strip()
    if not unit or left==right:raise ValueError("require distinct paired conditions and source unit")
    if contrast.get("relative") or series.get("interval"):
        raise ValueError("paired mode computes absolute within-unit differences; derive paired relative effects/intervals separately")
    precision=contrast.get("decimals",1)
    if type(precision)!=int or not 0<=precision<=10:raise ValueError("invalid decimal places")
    policy=cfg.get("incomplete","error")
    if policy not in ("error","complete_cases"):raise ValueError("choose error or complete_cases")
    missing=set(cfg.get("missing_tokens",["","NA"]));where=cfg.get("where",{})
    if not cfg.get("unit_column") and not cfg.get("unit_source","").strip():
        raise ValueError("declare unit_column or a unit_source locator")
    source=directory/cfg["csv"];units={};outside=[]
    with source.open(encoding="utf-8-sig",newline="") as f:
        for record,row in enumerate(csv.DictReader(f),2):
            if any(row[k]!=v for k,v in where.items()) or row[cfg["condition"]] not in (left,right):
                outside.append(record);continue
            key=row[cfg["id"]].strip();phase=row[cfg["condition"]];raw=row[cfg["value"]].strip()
            if not key:raise ValueError(f"empty paired-unit identifier at record {record}")
            if cfg.get("unit_column") and row[cfg["unit_column"]].strip()!=unit:
                raise ValueError(f"inconsistent measurement unit at record {record}")
            pair=units.setdefault(key,{})
            if phase in pair:raise ValueError(f"duplicate observation for {key!r}, {phase!r}; resolve replicate and condition first")
            try:value=None if raw in missing else Decimal(raw)
            except InvalidOperation as exc:raise ValueError(f"invalid measurement at record {record}") from exc
            if value is not None and (not value.is_finite() or not math.isfinite(float(value))):
                raise ValueError(f"nonfinite observation at record {record}")
            pair[phase]=dict(record=record,raw=raw,number=value)
    complete=[];excluded=[]
    for key,pair in sorted(units.items()):
        absent=[p for p in (left,right) if p not in pair]
        reported_missing=[p for p in (left,right) if p in pair and pair[p]["number"] is None]
        if absent or reported_missing:
            if policy=="error":raise ValueError(f"incomplete pair {key}; resolve scope or document complete-case policy")
            excluded.append(dict(id=key,absent=absent,reported_missing=reported_missing,
                present={p:{"record":r["record"],"raw":r["raw"]} for p,r in pair.items()}));continue
        l,r=pair[left],pair[right]
        complete.append(dict(id=key,reference_record=l["record"],target_record=r["record"],
             reference=l["raw"],target=r["raw"],change=str(r["number"]-l["number"])))
    if not complete:raise ValueError("no complete pairs in requested scope")
    avg=sum((Decimal(p["change"]) for p in complete),Decimal(0))/len(complete)
    diff_unit="pp" if unit=="%" else unit
    displayed=avg.quantize(Decimal(1).scaleb(-precision),rounding=ROUND_HALF_UP)
    label=f"Paired mean change: {displayed:+.{precision}f} {diff_unit}"
    n=len(complete);total=len(units)
    scope=" · ".join(str(k)+": "+str(v) for k,v in where.items())
    scope_line=f"{n}/{total} complete pairs"+(" · "+scope if scope else "")
    missing_sides={p for group in excluded for p in group["absent"]+group["reported_missing"]}
    exclusion_line=(f"{len(excluded)} excluded: missing "+"/".join(p for p in (left,right) if p in missing_sides)) if excluded else ""
    note=scope_line+("\n"+exclusion_line if exclusion_line else "")
    chart=parent.inset_axes([.15,.15,.82,.45]);chart.set_in_layout(False)
    title=chart.set_title(note,loc="left",fontsize=font_pt,color="#315b58",pad=3)
    title.set_gid("result-pair-coverage")
    def locate(_,renderer):
        box=parent.get_window_extent(renderer);px=renderer.points_to_pixels
        y0=box.y0+px(2.0*font_pt)
        title_h=title.get_window_extent(renderer).height
        y1=claim_artist.get_window_extent(renderer).y0-title_h-px(font_pt*.8)
        return Bbox.from_extents(box.x0+px(3.6*font_pt),y0,box.x1-px(.55*font_pt),max(y0+1,y1)).transformed(fig.transFigure.inverted())
    chart.set_axes_locator(locate)
    for i,p in enumerate(complete,1):
        line,=chart.plot([0,1],[float(p["reference"]),float(p["target"])],"o-",lw=1.45,ms=4.2,color="#356f77",alpha=.85)
        p["svg_id"]=f"result-pair-{i}";line.set_gid(p["svg_id"])
    chart.set_xlim(-.18,1.18);chart.set_xticks([0,1],[left,right]);chart.set_ylabel(series["ylabel"],fontsize=font_pt)
    chart.spines[["right","top"]].set_visible(False);chart.tick_params(labelsize=font_pt)
    chart.grid(axis="y",alpha=.18);chart.margins(y=.15)
    audit=dict(file=cfg["csv"],sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        reference=left,target=right,unit=unit,difference_unit=diff_unit,estimator="mean(target - reference) over complete matched units",
        complete_count=n,in_scope_unit_count=total,mean_change=str(avg),shown=label,scope_text=note,
        where=where,excluded_units=excluded,complete_units=complete,filtered_out_records=outside,
        record_numbering="header=1; first data record=2",unit_source=cfg.get("unit_source") or cfg.get("unit_column"))
    return label,audit,chart
