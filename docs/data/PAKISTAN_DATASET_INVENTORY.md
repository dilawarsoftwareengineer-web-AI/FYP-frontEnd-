# Pakistani dataset inventory

Retrieved 2026-12-27. Checksums, sizes and preprocessing version (`v3-data-2`): `data/manifests/pakistan_datasets.json`.
Raw files, PDFs and processed tables stay on the collecting machine (git-ignored).

## Used by V3

### 1. PSX listed-company panel, 2019 to 2023
- **Publisher:** researcher deposit on Zenodo, record 17429507, "Impact of Direct and Indirect Taxes on Sustainability of Pakistan Stock Exchange Listed Firms". Compiled from State Bank of Pakistan tables; it is a secondary source.
- **URL:** https://zenodo.org/records/17429507 . **Licence:** CC BY 4.0. **Status:** downloaded (2,690,721 bytes, xlsx).
- **Records:** 2,666 company rows; **usable 2,253** from 531 companies. Rejected: 349 empty, 56 without total assets, 7 with equity above assets, 1 duplicate company-year.
- **Fields used:** symbol, name, year, equity, total assets, sales, financial charges, profit before and after tax, taxation, paid-up capital (Rs million, converted to rupees).
- **By year:** 2019: 468, 2020: 469, 2021: 461, 2022: 395, 2023: 460.
- **Used by:** business credibility (training) and document intelligence (reference values).
- **Limits:** listed firms only, including mutual funds; no sector column; not audited against the filings by us.

### 2. psx-financials
- **Publisher:** Wasay Ijaz. **URL:** https://github.com/wasayijaz/psx-financials . **Licence:** MIT code, CC BY 4.0 data. **Status:** downloaded.
- **Records:** 2,492 facts (19 columns), 17 companies, 37 annual company-years, fiscal 2017 to 2026, mostly 2022 on. No exact duplicates.
- **Used by:** document reference values and a cross-check. Only 3 company-years overlap the Zenodo panel: sales and total assets agree within 1%, equity only within 10%.

### 3. DropMarkaz funding announcements
- **URL:** https://dropmarkaz.com/deals . **Licence:** CC BY 4.0. **Status:** downloaded.
- **Records:** 79 events (all usable), 62 startups, 2023-01-04 to 2026-10-07, 14 startups with more than one event, USD 346.39M disclosed, 23 amounts undisclosed.
- **Used by:** funding prediction feasibility. **Limits:** announced deals only.

### 4. Pakistan Startup Census
- **Publisher:** CHISEL, LUMS, via Open Data Pakistan. **URL:** https://opendata.com.pk/dataset/pakistan-startup-census . **Licence:** not stated; do not redistribute. **Status:** downloaded.
- **Records:** 553 rows, 120 empty, 1 duplicate name, **432 companies**, founded 1957 to 2018. No funding or financial fields.
- **Used by:** described only. Exactly one name also appears in DropMarkaz, so it adds nothing to a funding model.

### 5. Annual reports
- **Source:** listed companies' reports, via https://opendoors.pk/annual-reports-list/year/ . Companies' copyright; not redistributed. **Status:** 24 PDFs, 6,508 pages (123 without a text layer).
- **Coverage:** FY2020 for 12 companies, FY2023 for 6, FY2024 for 6.
- **Used by:** document intelligence (FY2020 development, later years test).

## Collected earlier, not used by V3
- **PSXpert** (https://github.com/MuHamzaSheikh/PSXpert, no licence): 430 of 543 annual rows are damaged and the rest is redundant with the panel.

## Investigated and not collected

| Source | What happened |
| --- | --- |
| SECP (secp.gov.pk) | HTTP 403 to automated requests; robots.txt states `ai-train=no`. Not used |
| PSX data portal (dps.psx.com.pk) | Terms forbid automated tools without written permission (marketdatarequest@psx.com.pk). Not collected |
| State Bank of Pakistan (sbp.org.pk) | 403 Access Denied. Its 2005 to 2023 statement analysis can be downloaded by hand in a browser |
| Mendeley Data (4 datasets, CC BY 4.0) | File downloads answered 403: `data/manifests/research_downloads.json` |
| invest2innovate | Report page loads; no direct data file found |
| World Bank Enterprise Survey | Excluded by project decision |

## Local snapshot check

`python ml_pakistan/reconcile.py <folder holding data/ and backend/ml/>` reads a local copy and compares it
with the manifests. On 28 December 2026: 28 of 28 listed files match their checksums; train, validation and
test hold 301, 100 and 101 companies with none in two parts; the saved model matches its configuration. Two
files on disk are listed in no manifest (`PSXpert.zip` and one file of the excluded survey) and are not used.
