"""Read work orders and locate literal evidence in the actual source PDFs."""
import argparse
import json
import re
from itertools import groupby
from pathlib import Path


def leaves(value, path=""):
    if isinstance(value, (dict, list)):
        entries = value.items() if isinstance(value, dict) else enumerate(value)
        if not value:
            yield path, value
        for key, child in entries:
            token = str(key).replace("~", "~0").replace("/", "~1")
            yield from leaves(child, path + "/" + token)
    else:
        yield path, value


def locate_pdf(path, terms):
    import fitz

    result = {term: {"total": 0, "hits": []} for term in terms}
    patterns = {}
    for term in terms:
        literal = re.escape(" ".join(term.split()))
        # Keep Fig. 2 distinct from Fig. 20/2a, while allowing adjacent CJK text.
        left = r"(?<![a-zA-Z0-9])" if term[0].isascii() and term[0].isalnum() else ""
        right = r"(?![a-zA-Z0-9])" if term[-1].isascii() and term[-1].isalnum() else ""
        patterns[term] = re.compile(left + literal + right, re.IGNORECASE)
    unreadable = []
    with fitz.open(path) as pdf:
        if pdf.needs_pass:
            return {"issue": "password_required"}
        for page in pdf:
            words = page.get_text("words")
            if not words:
                unreadable.append(page.number + 1)
            for _, group in groupby(words, key=lambda word: word[5]):
                group = list(group)
                line = " ".join(word[4] for word in group)
                spans = []
                start = 0
                for word in group:
                    spans.append((start, start + len(word[4]), word))
                    start += len(word[4]) + 1
                for term, pattern in patterns.items():
                    for hit in pattern.finditer(line):
                        entry = result[term]
                        entry["total"] += 1
                        if len(entry["hits"]) >= 12:
                            continue
                        box = fitz.Rect()
                        for left, right, word in spans:
                            if left < hit.end() and right > hit.start():
                                box |= fitz.Rect(word[:4])
                        visible = box * page.rotation_matrix
                        entry["hits"].append({
                            "page": page.number + 1,
                            "box_display_pt": [round(value, 2) for value in visible],
                            "context": line[max(0, hit.start()-100):hit.end()+160],
                        })
        return {"pages": len(pdf), "pages_without_text": unreadable, "matches": result}


def inspect(root, terms=()):
    case = json.loads((root / "case.json").read_text())
    orders, files, locations = [], [], {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(root).as_posix()
        files.append({"path": rel, "bytes": path.stat().st_size})
        if "workorder" in path.name.lower() and path.suffix.lower() == ".json":
            orders.extend({"file": rel, "pointer": key, "value": value}
                          for key, value in leaves(json.loads(path.read_text())))
        if terms and path.suffix.lower() == ".pdf":
            try:
                locations[rel] = locate_pdf(path, terms)
            except (ImportError, RuntimeError, ValueError, OSError) as error:
                locations[rel] = {"issue": str(error), "next": "Inspect original page with Poppler or OCR."}
    brief = dict(case_id=case["case_id"], output_contract=case["output_contract"],
                 workorder=orders, files=files)
    if terms:
        brief["pdf_sources"] = locations
    return brief


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--find", action="append", default=[], help="literal from this case; repeat for multiple terms")
    args = parser.parse_args()
    terms = list(dict.fromkeys(t.strip() for t in args.find))
    if any(not term for term in terms):
        parser.error("--find needs a nonempty literal")
    args.out.write_text(json.dumps(inspect(args.input, terms), ensure_ascii=False, indent=2))
