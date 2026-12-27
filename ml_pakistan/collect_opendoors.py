"""Download a sample of annual reports from opendoors.pk for companies that also have PSX figures.

Usage (from the repository root):
    python ml_pakistan/collect_opendoors.py [--limit 12] [--max-mb 60]
    python ml_pakistan/collect_opendoors.py --reports MLCF:2023,NBP:2023   (adds to the manifest)

Reports remain the copyright of the companies that published them: they are kept locally
(data/documents is git-ignored) and are not redistributed. Requests are made one at a time
with a pause between them.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import httpx

ROOT = Path(__file__).resolve().parents[1]
LIST_URL = "https://opendoors.pk/annual-reports-list/year/"
PSX_ZIP = ROOT / "data/raw/psx_financial_statements/wasayijaz_psx-financials.zip"
OUT = ROOT / "data/documents/original_pdfs"
MANIFEST = ROOT / "data/metadata/source_information/opendoors_manifest.csv"
PAUSE_SECONDS = 4


def covered_tickers() -> list[str]:
    with zipfile.ZipFile(PSX_ZIP) as z:
        with z.open("psx-financials-main/data/facts.csv") as f:
            return sorted({r["symbol"] for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))})


def main(limit: int, max_mb: int, reports: str = "") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with httpx.Client(follow_redirects=True, timeout=120, headers={"User-Agent": "academic research script"}) as client:
        listing = client.get(LIST_URL).text
        pages = {m.group(1): m.group(0) for m in re.finditer(r"annual-reports/([A-Z0-9]+)/20\d\d/[^'\"<>]+", listing)}
        wanted = ([tuple(r.split(":")) for r in reports.split(",")] if reports else
                  [(t, pages[t].split("/")[2]) for t in covered_tickers() if t in pages][:limit])
        for symbol, year in wanted:
            path = pages[symbol].strip().split("/")
            path[2] = year
            page = "https://opendoors.pk/" + quote("/".join(path), safe="/&()-.,")
            row = {"symbol": symbol, "year": year, "page": page, "file_url": "", "status": "", "bytes": 0,
                   "sha256": "", "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            rows.append(row)
            try:
                time.sleep(PAUSE_SECONDS)
                match = re.search(r"https://drive\.google\.com/uc\?id=[\w-]+(?:&(?:amp;|#038;)?export=download)?",
                                  client.get(page + "/").text)
                if not match:
                    row["status"] = "no download link"
                    continue
                row["file_url"] = match.group(0).replace("&amp;", "&").replace("&#038;", "&")
                time.sleep(PAUSE_SECONDS)
                data = bytearray()
                with client.stream("GET", row["file_url"]) as r:
                    for chunk in r.iter_bytes():
                        data += chunk
                        if len(data) > max_mb * 1024 * 1024:
                            break
                if len(data) > max_mb * 1024 * 1024:
                    row["status"] = f"skipped: larger than {max_mb} MB"
                elif not data.startswith(b"%PDF"):
                    row["status"] = "not a PDF (Drive confirmation or error page)"
                else:
                    (OUT / f"{symbol}_{year}.pdf").write_bytes(data)
                    row.update(status="downloaded", bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            except httpx.HTTPError as e:
                row["status"] = f"failed: {type(e).__name__}"
            finally:
                print(symbol, year, row["status"], row["bytes"], flush=True)
    append = bool(reports) and MANIFEST.exists()
    with MANIFEST.open("a" if append else "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        if not append:
            writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--max-mb", type=int, default=60)
    ap.add_argument("--reports", default="")
    a = ap.parse_args()
    main(a.limit, a.max_mb, a.reports)
