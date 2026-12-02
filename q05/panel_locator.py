"""Associate a displayed PDF crop with its local caption and optional printed panel tag."""
import math
import re

import fitz

from evidence import matches, norm


# The complete identifier is parsed before comparison: Fig. 1, Fig. 10 and Fig. S1 differ.
NAME = re.compile(r"^(?:fig(?:ure)?\.?|图)\s*(S?\d+(?:\.\d+)*[A-Z]?)(?![A-Za-z0-9_])", re.I)


PANEL_TAG = re.compile(r"^\(?([a-z]|\d{1,2})\)?[.)]?$", re.I)


def _clean(text):
    return norm(text).casefold()


def _region(page, coords):
    if len(coords) != 4 or not all(type(x) in (int, float) and math.isfinite(x) for x in coords):
        raise ValueError("provide four finite displayed page coordinates")
    rect = fitz.Rect(coords)
    if rect.is_empty or not page.rect.contains(rect):
        raise ValueError("PDF region is empty or outside the displayed physical page")
    return rect


def _distance(figure, caption, side):
    """Distance on the requested caption side, or None if alignment/order disagree."""
    if side == "inside":
        return 0.0 if figure.contains(caption) else None
    if side in ("below", "above"):
        overlap = min(figure.x1, caption.x1) - max(figure.x0, caption.x0)
        width = min(figure.width, caption.width)
        gap = caption.y0 - figure.y1 if side == "below" else figure.y0 - caption.y1
    elif side in ("left", "right"):
        overlap = min(figure.y1, caption.y1) - max(figure.y0, caption.y0)
        width = min(figure.height, caption.height)
        gap = caption.x0 - figure.x1 if side == "right" else figure.x0 - caption.x1
    else:
        raise ValueError("caption side must be above, below, left, right or inside")
    return max(0.0, gap) if gap >= -1 and overlap >= .5 * width else None


def _labels(page):
    headers = []
    printed_tags = []
    for block in page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"]).strip()
            marker = NAME.match(text)
            box = fitz.Rect(line["bbox"]) * page.rotation_matrix
            if marker:
                headers.append((marker.group(1).casefold(), box, text))
            if PANEL_TAG.fullmatch(text):
                printed_tags.append((text, box))
    return headers, printed_tags


def locate_panel(page, ref):
    """Return verified displayed crop coordinates for a native PDF text caption."""
    if type(ref["page"]) is not int or ref["page"] != page.number + 1:
        raise ValueError("workorder physical page differs from the open PDF page")
    a = ref["panel_anchor"]
    figure = str(a["figure"]).strip()
    wanted = NAME.fullmatch(figure)
    if wanted is None:
        raise ValueError("expected a complete figure identifier such as Fig. 1 or Figure S2")
    crop = _region(page, ref["crop"])
    window = _region(page, a["box"])
    side = a.get("side", "below")
    limit = a.get("max_gap_pt", 36)
    if type(limit) not in (int, float) or not math.isfinite(limit) or limit < 0:
        raise ValueError("invalid permitted caption gap")

    # Compare against actual text-line geometry; a large claimed caption window
    # must not make the same-page neighbouring figure appear adjacent.
    headers, printed_tags = _labels(page)
    visible_headers = [(ident, box) for ident, box, _ in headers if window.contains(box)]
    if len(visible_headers) != 1 or visible_headers[0][0] != wanted.group(1).casefold():
        raise ValueError("caption region does not isolate the declared figure number")
    _, actual = visible_headers[0]
    text = page.get_textbox(window * page.derotation_matrix).strip()
    if not _clean(a["caption"]) or not matches(_clean(a["caption"]), _clean(text)):
        raise ValueError("caption excerpt not found in its declared local region")
    gap = _distance(crop, actual, side)
    if gap is None or gap > limit:
        raise ValueError("caption header and proposed crop do not have the declared spatial relationship")
    for _, box, _ in headers:
        if box == actual:
            continue
        other_gaps = [_distance(crop, box, direction) for direction in ("above", "below", "left", "right")]
        if crop.contains(box) or any(d is not None and d <= gap for d in other_gaps):
            raise ValueError("crop contains or is as close to a competing caption; inspect source page")
    result = dict(page=ref["page"], figure=figure, caption=text, caption_box=list(actual), caption_window=list(window),
                  crop=list(crop), side=side, gap_pt=gap)
    if "subpanel" in a:
        tag = a["subpanel"]
        bounds = _region(page, tag["box"])
        label = str(tag["label"]).strip()
        actual_label = page.get_textbox(bounds * page.derotation_matrix)
        if not label or not crop.contains(bounds) or _clean(actual_label) != _clean(label):
            raise ValueError("printed subpanel label must be isolated within this crop")
        # Match style too. For example, isolated tick values must not count as
        # sibling labels when the printed panel uses parenthesized letters.
        tag_match = PANEL_TAG.fullmatch(label)
        if tag_match:
            style = label[:tag_match.start(1)], label[tag_match.end(1):]
            for sibling, box in printed_tags:
                m = PANEL_TAG.fullmatch(sibling)
                same_style = (sibling[:m.start(1)], sibling[m.end(1):]) == style
                same_alphabet = m.group(1).isalpha() == tag_match.group(1).isalpha()
                if same_style and same_alphabet and crop.contains(box) and not bounds.contains(box):
                    raise ValueError("crop includes a competing printed subpanel label")
        result["subpanel"] = dict(label=tag["label"], box=list(bounds))
    return result


CITATION = re.compile(r"(?<![a-z])(?:fig(?:ure)?\.?|图)\s*(S?\d+(?:\.\d+)*[a-z]?)(?![a-z0-9_])", re.I)


def source_crop(page, source_panel, source_label):
    """Resolve a workorder against the selected physical page, in displayed points."""
    crop = _region(page, source_panel["crop"])
    base = dict(page=page.number + 1, rotation=page.rotation, crop=list(crop),
                coordinates="displayed PDF points", unrotated_crop=list(crop * page.derotation_matrix))
    label = str(source_label)
    citations = {}
    tags = {}
    for match in CITATION.finditer(label):
        key = match.group(1).casefold()
        citations[key] = match.group()
        trailing = re.match(r"\s*(\([a-z]\))", label[match.end():], re.I)
        if trailing:
            tags.setdefault(key, set()).add(trailing[1].casefold())
    anchor = source_panel.get("panel_anchor")
    figure = source_panel.get("figure")
    if anchor:
        if figure and _figure_id(figure) != _figure_id(anchor["figure"]):
            raise ValueError("short and full figure identifiers disagree")
        figure = anchor["figure"]
    if figure is None and len(citations) == 1:
        figure = next(iter(citations.values()))
    if figure is None:
        return dict(base, status="coordinates_only")
    ident = _figure_id(figure)
    if citations and ident not in citations:
        raise ValueError("declared PDF figure conflicts with the panel's source citation")
    if anchor is None:
        headers, _ = _labels(page)
        matches = [(box, text) for number, box, text in headers if number == ident]
        if len(matches) != 1:
            raise ValueError("figure header missing or ambiguous; inspect PDF and specify panel_anchor")
        box, text = matches[0]
        candidates = [(distance, side) for side in ("below", "above", "right", "left", "inside")
                      if (distance := _distance(crop, box, side)) is not None]
        if not candidates:
            raise ValueError("crop is not aligned with the named figure caption")
        _, side = min(candidates)
        window = (box + (-1, -1, 1, 1)) & page.rect
        anchor = dict(figure=figure, caption=text, box=list(window), side=side)
    cited_tags = tags.get(ident, set())
    if cited_tags:
        anchor = dict(anchor)
        if "subpanel" in anchor:
            if _clean(anchor["subpanel"]["label"]) not in cited_tags:
                raise ValueError("printed subpanel disagrees with the source citation")
        elif len(cited_tags) == 1:
            tag = next(iter(cited_tags))
            _, printed = _labels(page)
            local = [box for text, box in printed if _clean(text) == tag and crop.contains(box)]
            if len(local) != 1:
                raise ValueError("the crop does not isolate the subpanel named in the source citation")
            window = (local[0] + (-.5, -.5, .5, .5)) & crop
            anchor["subpanel"] = dict(label=tag, box=list(window))
        else:
            raise ValueError("multiple subpanels cited; select the exact subpanel or cite the whole figure")
    verified = locate_panel(page, dict(source_panel, panel_anchor=anchor))
    return {**base, **verified, "status": "caption_verified"}


def _figure_id(label):
    match = NAME.fullmatch(str(label).strip())
    if match is None:
        raise ValueError("expected a complete figure identifier such as Fig. 1")
    return match.group(1).casefold()
