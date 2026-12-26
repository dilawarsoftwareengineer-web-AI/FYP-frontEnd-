"""Download the SEC Regulation Crowdfunding (Form C) and Form D data sets.

Both are US government data published by the SEC Division of Economic and Risk Analysis:
  https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets
  https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets

The SEC's fair-access rules require automated clients to identify themselves with a
contact address. It is read from SEC_CONTACT_EMAIL, sent only to sec.gov, and never
written to disk.

Usage (from the backend folder):
    PowerShell:  $env:SEC_CONTACT_EMAIL="you@example.com"; python -m ml.sec_download
    bash:        SEC_CONTACT_EMAIL=you@example.com python -m ml.sec_download
Files already present are skipped, so an interrupted run can simply be repeated.
You can also save the ZIP files from a browser into ml/data/raw/form_c and ml/data/raw/form_d.
"""
from __future__ import annotations

import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent / "data" / "raw"
BASE = "https://www.sec.gov"
SOURCES = {
    "form_c": BASE + "/data-research/sec-markets-data/crowdfunding-offerings-data-sets",
    "form_d": BASE + "/data-research/sec-markets-data/form-d-data-sets",
}


def fetch(url: str, agent: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": agent, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main() -> int:
    email = os.getenv("SEC_CONTACT_EMAIL", "").strip()
    if "@" not in email:
        print("Set SEC_CONTACT_EMAIL to a contact address first (see the top of this file).")
        return 2
    agent = f"VentureBridge-FYP-research {email}"
    total = failed = 0
    for folder, page in SOURCES.items():
        out = RAW / folder
        out.mkdir(parents=True, exist_ok=True)
        try:
            html = fetch(page, agent).decode("utf-8", "replace")
        except urllib.error.URLError as exc:
            print(f"Could not open the {folder} listing: {exc}")
            return 1
        links = sorted(set(re.findall(r'href="([^"]+\.zip)"', html)))
        print(f"{folder}: {len(links)} files listed")
        for link in links:
            url = link if link.startswith("http") else BASE + link
            dest = out / url.rsplit("/", 1)[1]
            if dest.exists() and dest.stat().st_size > 0:
                continue
            try:
                data = fetch(url, agent)
                tmp = dest.with_suffix(".part")
                tmp.write_bytes(data)
                tmp.replace(dest)
                total += 1
                print(f"  {dest.name}  {len(data) / 1e6:.1f} MB")
            except urllib.error.URLError as exc:
                failed += 1
                print(f"  FAILED {dest.name}: {exc}")
            time.sleep(0.5)  # SEC allows at most 10 requests per second
    print(f"Done: {total} downloaded, {failed} failed. Files are in {RAW}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
