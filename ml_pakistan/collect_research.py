"""Download openly licensed (CC BY 4.0) research datasets on Pakistani listed companies.

Usage (from the repository root):  python ml_pakistan/collect_research.py
Uses the public APIs of Mendeley Data and Zenodo. Files are kept in data/raw (git-ignored);
their sources and checksums are recorded in data/manifests/research_downloads.json.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/research_datasets"
MANIFEST = ROOT / "data/manifests/research_downloads.json"
MENDELEY = ["99m6jt7r89", "zhbj68k3pp", "4htdxdzvzw", "mhh659bcy6"]
ZENODO = ["17429507"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    records = []
    with httpx.Client(follow_redirects=True, timeout=120, headers={"User-Agent": "academic research script"}) as client:
        def save(source: str, url: str, filename: str, meta: dict) -> None:
            response = client.get(url)
            if response.status_code != 200:  # the publisher refuses automated download: record, do not work around
                records.append({**meta, "file": filename, "download_url": url, "status": f"refused: HTTP {response.status_code}"})
                print(filename, "refused", response.status_code)
                return
            data = response.content
            path = OUT / f"{source}__{filename}"
            path.write_bytes(data)
            records.append({**meta, "status": "downloaded", "file": path.name, "download_url": url, "bytes": len(data),
                            "sha256": hashlib.sha256(data).hexdigest(),
                            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")})
            print(path.name, len(data))
            time.sleep(2)

        for dataset in MENDELEY:
            base = f"https://data.mendeley.com/public-api/datasets/{dataset}"
            info = client.get(base).raise_for_status().json()
            meta = {"source": f"mendeley_{dataset}", "title": info["name"], "publisher": "Mendeley Data",
                    "url": f"https://data.mendeley.com/datasets/{dataset}", "doi": (info.get("doi") or {}).get("id"),
                    "license": info["data_licence"]["short_name"]}
            files = client.get(base + "/files", params={"folder_id": "root", "version": info.get("version", 1)}).json()
            seen = set()
            for f in files:
                if f["filename"].lower().endswith((".xlsx", ".xls", ".csv")) and f["filename"] not in seen:
                    seen.add(f["filename"])
                    save(meta["source"], f["content_details"]["download_url"], f["filename"], meta)
        for record in ZENODO:
            info = client.get(f"https://zenodo.org/api/records/{record}").raise_for_status().json()
            meta = {"source": f"zenodo_{record}", "title": info["metadata"]["title"], "publisher": "Zenodo",
                    "url": f"https://zenodo.org/records/{record}", "doi": info.get("doi"),
                    "license": info["metadata"]["license"]["id"]}
            for f in info["files"]:
                save(meta["source"], f["links"]["self"], f["key"], meta)
    MANIFEST.write_text(json.dumps(records, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
