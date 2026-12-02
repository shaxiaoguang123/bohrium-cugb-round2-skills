"""Bind audience-route evidence to concrete objects in the saved editable talk."""
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pptx import Presentation

from evidence import audit, evidence, keyed, matches, norm, operand, ppt_text, source_text, table


def _target(deck, page_for_key, spec):
    key = spec["page_key"]
    number = page_for_key.get(key)
    if type(number) is not int or not 1 <= number <= len(deck.slides):
        raise ValueError(f"retained page {key!r} is missing")
    slide = deck.slides[number - 1]
    if not ({"shape_id", "shape_name"} & spec.keys()):
        raise ValueError(f"choose an editable object on {key!r} by ID or name")
    found = [shape for shape in slide.shapes
             if ("shape_id" not in spec or shape.shape_id == spec["shape_id"])
             and ("shape_name" not in spec or shape.name == spec["shape_name"])]
    if len(found) != 1:
        raise ValueError(f"object is absent or ambiguous on {key!r}")
    obj = found[0]
    if min(obj.width, obj.height) <= 0 or obj.left >= deck.slide_width or obj.top >= deck.slide_height or obj.left + obj.width <= 0 or obj.top + obj.height <= 0:
        raise ValueError(f"object lies outside the slide on {key!r}")
    props = obj._element.xpath(".//p:cNvPr")
    if (props and props[0].get("hidden") in ("1", "true")) or hasattr(obj, "shapes"):
        raise ValueError(f"select a visible, individual object on {key!r}")
    return number, slide, obj


def _regular(slide):
    return slide._element.get("show") not in ("0", "false")


def _chart_point(chart, selection, unit):
    plots = list(chart.plots)
    if len(plots) != 1 or not hasattr(plots[0], "categories"):
        raise ValueError("bind a single category chart or its separate visible evidence label")
    plot = plots[0]
    series = [s for s in plot.series if s.name == selection["series"]]
    categories = [i for i, c in enumerate(plot.categories) if c.label == selection["category"]]
    if len(series) != 1 or len(categories) != 1:
        raise ValueError("series or category is missing or ambiguous")
    value = series[0].values[categories[0]]
    if value is None:
        raise ValueError("selected chart point contains no value")
    axis = chart.value_axis
    if not axis.has_title or not axis.axis_title.has_text_frame or norm(axis.axis_title.text_frame.text) != norm(unit):
        raise ValueError("value axis must display the source unit as its title")
    return Decimal(str(value))


def verify_spoken_sources(saved_deck, spec, source_root, page_for_key):
    """Read a saved PPTX. Every declared claim must resolve, or raise ValueError."""
    bindings = spec.get("claim_bindings", [])
    if not bindings:
        return {"status": "unrequested", "claims": []}
    root = Path(source_root).resolve()
    path = Path(saved_deck)
    deck = Presentation(path)
    for cached in (keyed, source_text, table):
        cached.cache_clear()
    if len(set(page_for_key.values())) != len(page_for_key):
        raise ValueError("two stable page keys refer to the same physical slide")
    by_id = {b["id"]: b for b in bindings}
    if len(by_id) != len(bindings):
        raise ValueError("duplicate claim binding ID")
    claims = []
    routes = {}
    for bind in bindings:
        ident = bind["id"]
        role = bind["role"]
        if role not in {"result", "limit", "defense"}:
            raise ValueError(f"{ident}: choose result, limit or defense")
        n, slide, obj = _target(deck, page_for_key, bind)
        if role in {"result", "limit"} and not _regular(slide):
            raise ValueError(f"{ident}: main claim or qualification is on a hidden slide")
        source = bind["source"]
        original = (root / source["file"]).resolve()
        if not original.is_relative_to(root):
            raise ValueError(f"{ident}: source outside material folder")
        suffix = original.suffix.lower()
        if suffix == ".json" and ("pointer" not in source or not source["pointer"]):
            raise ValueError(f"{ident}: select the specific JSON record")
        if suffix == ".csv":
            if not {"record", "column"} <= source.keys() or type(source["record"]) is not int or source["record"] < 1:
                raise ValueError(f"{ident}: select a CSV data row and column")
            try:
                row = table(original)[source["record"] - 1]
                conditions = source.get("where", {})
                if any(norm(row[k]) != norm(v) for k, v in conditions.items()):
                    raise ValueError(f"{ident}: source row does not match its comparison condition")
            except (KeyError, IndexError) as exc:
                raise ValueError(f"{ident}: source row or condition is missing") from exc
        quote = source["quote"]
        target = dict(page=n, shape_id=obj.shape_id)
        selected_text = None
        native_point = None
        if obj.has_table:
            cell = bind.get("cell")
            if not isinstance(cell, list) or len(cell) != 2 or not all(type(i) is int and i >= 1 for i in cell):
                raise ValueError(f"{ident}: select the exact table cell with 1-based row and column")
            r, c = cell
            if r > len(obj.table.rows) or c > len(obj.table.columns):
                raise ValueError(f"{ident}: table cell outside the visible table")
            selected_text = obj.table.cell(r - 1, c - 1).text
        if obj.has_chart:
            if "point" not in bind or "calculation" in bind or not source.get("unit"):
                raise ValueError(f"{ident}: choose a native series/category point with source unit, or bind a separate text label")
            if not source.get("unit_column") and not source.get("unit_pointer"):
                raise ValueError(f"{ident}: chart point needs an independently sourced unit")
            point = bind["point"]
            for label in ("series", "category"):
                if suffix == ".csv" and point.get(label + "_column"):
                    identity = row.get(point[label + "_column"])
                elif suffix == ".json" and point.get(label + "_pointer"):
                    identity = evidence(original, {"pointer": point[label + "_pointer"]})
                else:
                    raise ValueError(f"{ident}: locate the chart {label} in the original record")
                if norm(identity) != norm(point[label]):
                    raise ValueError(f"{ident}: chart {label} differs from its source record")
            expected = operand(root, source)
            if _chart_point(obj.chart, bind["point"], source["unit"]) != expected:
                raise ValueError(f"{ident}: selected chart point differs from its source value")
            native_point = dict(**bind["point"], value=str(expected), unit=source["unit"])
        claim = dict(id=ident, source=source, target=target)
        if "calculation" in bind:
            claim["calculation"] = bind["calculation"]
        elif native_point is None:
            target["text"] = quote
        if not str(quote).strip():
            raise ValueError(f"{ident}: source excerpt is empty")
        if role == "result" and "calculation" not in bind and native_point is None:
            try:
                raw_number = Decimal(norm(quote).replace("−", "-"))
            except InvalidOperation:
                raw_number = None
            if raw_number is not None:
                if not source.get("unit") or not (source.get("unit_column") or source.get("unit_pointer")):
                    raise ValueError(f"{ident}: a bare numeric result needs a source value and verified unit")
                if operand(root, source) != raw_number:
                    raise ValueError(f"{ident}: numeric claim differs from the complete source value")
                actual = selected_text if selected_text is not None else ppt_text([obj])
                labels = [str(quote) + separator + source["unit"] for separator in (" ", "")]
                target["text"] = next((label for label in labels if matches(label, actual)), labels[0])
        locator = dict(role=role, page_key=bind["page_key"], page=n, shape_id=obj.shape_id, shape_name=obj.name)
        if selected_text is not None:
            locator["cell"] = bind["cell"]
            locator["cell_text"] = selected_text
        if native_point is not None:
            locator["point"] = native_point
        if role == "limit":
            primary = by_id.get(bind.get("qualifies"))
            if not primary or primary["role"] != "result" or primary["page_key"] != bind["page_key"]:
                raise ValueError(f"{ident}: qualification must be visible on the same page as its result")
            locator["qualifies"] = primary["id"]
        if "notes_text" in bind:
            notes = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
            if notes is None or not matches(bind["notes_text"], notes.text):
                raise ValueError(f"{ident}: expected spoken cue is missing from the same page")
            locator["notes_text"] = bind["notes_text"]
        if role == "defense" and "via" in bind:
            via = bind["via"]
            start_n, start, button = _target(deck, page_for_key, via)
            if start_n == n or not _regular(start):
                raise ValueError(f"{ident}: answer must be reachable from a different, visible main slide")
            try:
                dest = button.click_action.target_slide
            except (ValueError, KeyError) as exc:
                raise ValueError(f"{ident}: button lacks the expected internal slide jump") from exc
            if dest is None or dest.part != slide.part:
                raise ValueError(f"{ident}: actual button destination differs from its evidence page")
            locator["via"] = dict(page_key=via["page_key"], page=start_n, shape_id=button.shape_id)
        elif role == "defense" and not _regular(slide):
            raise ValueError(f"{ident}: a hidden evidence slide needs an explicit jump from the main route")
        elif role == "defense" and not any(b["role"] == "result" and b["page_key"] == bind["page_key"] for b in bindings):
            raise ValueError(f"{ident}: defense on a separate backup page needs its actual jump")
        claims.append(claim)
        routes[ident] = locator
    checked = audit(root, claims, path)
    failures = [row["id"] + ": " + ", ".join(row["issues"]) for row in checked["claims"] if row["issues"]]
    if failures:
        raise ValueError("; ".join(failures))
    for row in checked["claims"]:
        route = routes[row["id"]]
        if "point" in route:
            expected = route["point"]["value"] + " " + route["point"]["unit"]
        elif "recomputed" in row:
            expected = row["recomputed"]["display"]
        else:
            expected = row["target"]["text"]
        if "cell_text" in route and not matches(expected, route["cell_text"]):
            raise ValueError(f"{row['id']}: selected table cell differs from its source evidence")
        if "notes_text" in route:
            if not matches(expected, route["notes_text"]):
                raise ValueError(f"{row['id']}: declared spoken cue must retain its verified evidence phrase")
        row["route"] = route
    checked["status"] = "located"
    return checked
