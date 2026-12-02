"""Bind the authored diagram to locators in the original source materials."""
import hashlib
from functools import lru_cache
from pathlib import Path

from evidence import evidence, matches, norm, table


@lru_cache(maxsize=64)
def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()


def bind_sources(spec, spec_dir):
    if "source_root" not in spec:
        if any("source_ref" in item for group in ("nodes","edges","compartments") for item in spec[group]):
            raise ValueError("source_ref needs the original source_root")
        return
    root = (spec_dir / spec["source_root"]).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("source_root must be a directory")
    for group in ("compartments", "nodes", "edges"):
        for item in spec[group]:
            ref = item.get("source_ref")
            if not ref and group != "edges":
                continue
            if not ref:
                raise ValueError(f"missing source_ref on {item['id']}")
            rel = Path(ref["file"])
            path = (root / rel).resolve(strict=True)
            if rel.is_absolute() or not path.is_relative_to(root):
                raise ValueError("source locator outside original inputs")
            suffix = path.suffix.lower()
            locator = {".pdf":"page", ".csv":"record", ".json":"pointer"}.get(suffix)
            if locator and locator not in ref:
                raise ValueError(f"{rel} needs a {locator} locator")
            if suffix not in (".pdf",".csv",".json",".txt",".md"):
                raise ValueError("use the original page, record or passage of a supported source")
            quote = ref["quote"]
            if not isinstance(quote, str) or not matches(quote, evidence(path, ref)):
                raise ValueError("source quote differs for " + item["id"])
            for field, column in ref.get("bind", {}).items():
                if suffix != ".csv" or field not in ("id","from","to","type","condition","evidence_level"):
                    raise ValueError("bind needs an explicit CSV field mapping")
                if field not in item or norm(item[field]) != norm(table(path)[ref["record"]-1][column]):
                    raise ValueError("source " + field + " differs on " + item["id"])
            item["verified_source_sha256"] = fingerprint(path)
