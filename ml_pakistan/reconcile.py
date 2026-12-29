"""Check a local copy of the research data against what the project says about it. Reads only.

    python ml_pakistan/reconcile.py <folder that holds data/ and backend/ml/>

Exit code 1 if a listed file is missing or changed, a company is in two parts of the split, or a
saved model is not the one its configuration describes.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def entries(node):
    """Every object in a manifest that names a file and its checksum."""
    if isinstance(node, dict):
        if node.get("sha256") and (node.get("path") or node.get("file")):
            yield node.get("path") or node.get("file"), node["sha256"]
        for value in node.values():
            yield from entries(value)
    elif isinstance(node, list):
        for value in node:
            yield from entries(value)


def reconcile(snapshot: Path) -> dict:
    folders = (snapshot / "data/raw", snapshot / "data/documents/original_pdfs")
    on_disk = {p: digest(p) for folder in folders for p in sorted(folder.rglob("*")) if p.is_file()}
    by_hash = {h: p for p, h in on_disk.items()}
    listed: dict[str, str] = {}
    for name in ("pakistan_datasets.json", "research_downloads.json"):
        for where, sha in entries(json.loads((REPO / "data/manifests" / name).read_text(encoding="utf-8"))):
            listed[sha] = where
    with (REPO / "data/metadata/source_information/opendoors_manifest.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["sha256"]:
                listed.setdefault(row["sha256"], f"annual report {row['symbol']} {row['year']}")
    missing = sorted(where for sha, where in listed.items() if sha not in by_hash)
    unlisted = Counter(p.relative_to(snapshot / "data").parts[1] for p, h in on_disk.items() if h not in listed)

    splits: dict[str, set] = {}
    table = snapshot / "data/processed/financial_data/business_credibility.csv"
    with table.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        splits.setdefault(row["split"], set()).add(row["symbol"])
    parts = list(splits.values())
    shared = sorted({c for i, a in enumerate(parts) for b in parts[i + 1:] for c in a & b})

    folder = REPO / "backend/ml/artifacts/v3/business_credibility"
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    recorded = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))["data"]["splits"]
    model = snapshot / "backend/ml/artifacts/v3/business_credibility" / config["file"]
    counts = {k: {"company_years": sum(r["split"] == k for r in rows), "companies": len(v)} for k, v in splits.items()}
    return {"files_listed": len(listed), "files_matching": len(listed) - len(missing), "missing_or_changed": missing,
            "files_on_disk": len(on_disk), "on_disk_but_not_listed": dict(unlisted),
            "splits": counts, "splits_match_recorded_metrics": counts == recorded, "companies_in_two_parts": shared,
            "model_file_matches_config": model.is_file() and digest(model) == config["sha256"]}


if __name__ == "__main__":
    result = reconcile(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    ok = not result["missing_or_changed"] and not result["companies_in_two_parts"] and result["model_file_matches_config"] \
        and result["splits_match_recorded_metrics"]
    sys.exit(0 if ok else 1)
