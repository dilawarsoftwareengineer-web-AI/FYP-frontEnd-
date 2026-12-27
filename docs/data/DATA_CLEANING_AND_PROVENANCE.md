# Data cleaning and provenance

## Layout
| Folder | Content | In git |
| --- | --- | --- |
| `data/raw/` | Downloads exactly as received | no |
| `data/documents/` | Annual report PDFs, extracted text, scoring table | no |
| `data/processed/` | Cleaned tables | no |
| `data/manifests/` | Source, licence, checksum and quality per dataset | yes |
| `data/metadata/` | Sources, download log, data dictionary, quality statistics | yes |

## Rules
- Raw files are only read. Sources are cleaned separately and are not merged into one training table.
- A missing value stays missing. It is never turned into zero and never read as a sign of fraud.
- Company names are normalised for matching only; a match does not prove the same legal entity.
- Every extracted document figure keeps company, year, metric, value, currency, unit, document, page, method, confidence and verification status.

## The three V3 datasets
| File (`data/processed/`) | Rows | Made by |
| --- | --- | --- |
| `financial_data/business_credibility.csv` (ratios and split) | 2,079 company-years | `train_v3.py` |
| `funding_data/funding_events.csv` (with 12-month label) | 79 events | `preprocess.py` |
| `annual_report_data/document_fields.csv` | one row per figure and year | `documents.py` |

`verification_status` in the document fields says whether a figure *matches a structured source*, *differs* or is *not verifiable*. It does not mean an auditor or the platform verified it.

## Funding label
"Another announced event within 365 days." An event younger than 365 days at the last date in the data is marked *follow-up too short* and excluded, not counted as a negative.

## Reproducing
Needs `backend/.venv` plus `pip install -r ml_pakistan/requirements.txt`. Download the files listed in the manifest, then from the repository root:

```
python ml_pakistan/collect_research.py                    # research datasets
python ml_pakistan/collect_opendoors.py                   # annual reports (also --reports SYM:YEAR ...)
python ml_pakistan/preprocess.py
python ml_pakistan/documents.py
python ml_pakistan/train_v3.py
```
