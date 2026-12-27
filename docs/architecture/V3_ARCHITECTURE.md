# V3 architecture (experimental)

V3 is a separate set of components built on Pakistani data. v1 and v2 are not changed or called by it.

```
data/raw ─> ml_pakistan/preprocess.py ─> data/processed ─> train_v3.py ─> backend/ml/artifacts/v3/
annual report PDFs ─> documents.py (evaluation)

statement PDF ─> app/assessment/extraction.py ─┐
declared figures, badge, alerts ───────────────┼─> app/assessment/service.py ─> table v3_assessments ─> API ─> UI
app/assessment/credibility.py (+ model) ───────┘
```

## Components
| Component | Method | Artifact (`backend/ml/artifacts/v3/`) | Status |
| --- | --- | --- | --- |
| Business credibility | Arithmetic rules, plus Local Outlier Factor on 7 ratios | `business_credibility/` | experimental |
| Funding prediction | none | `funding_prediction/status.json` | not trainable |
| Document intelligence | Rules on the PDF text layer | `document_intelligence/` | experimental |

## Business credibility
- **Features:** equity/assets, profit/assets, sales/assets, net margin, tax share, sales growth, asset growth. The first four are required; otherwise the check is "not assessed".
- **Preparation:** gaps filled with the training median, values clipped to the 1st to 99th training percentile, robust scaling.
- **Selection:** robust z-score, Isolation Forest and Local Outlier Factor were compared on validation companies; thresholds aim at flagging 5%.
- **Loading:** the file's SHA-256 must match `config.json`, else "model unavailable".
- **Kept separate:** data quality, anomaly, consistency with declared figures, regulatory status (not assessed) and fraud (not assessed).

## Document intelligence
- Statement pages are recognised by content; multi-year summaries, analysis pages, auditor reports and instrument notes are skipped.
- Items: revenue, gross profit, profit before and after tax, total assets, equity. Unconsolidated statements are preferred.
- Units come from the page, else from the other statement pages.
- No OCR, and no table library (PyMuPDF, pdfplumber, Camelot, Tabula were not used): `pypdfium2`, already a dependency, reads the text. Scans give no figures.
- Uploads are processed in memory (size limit `MAX_UPLOAD_MB`, 700 pages, 6 per minute per user) and not stored.

## Training and extraction instructions
See `docs/data/DATA_CLEANING_AND_PROVENANCE.md` for the commands. Retraining rewrites the artifact and its recorded hash; rerun the backend tests afterwards. To read one PDF from Python, with `backend` on the path:

```python
from app.assessment import extraction
figures = extraction.extract(open("statement.pdf", "rb").read())["figures"]
```

## Limitations and future work
- Trained on listed companies; small private businesses can look unusual for ordinary reasons.
- Equity multiplied by three is hardly ever noticed by the anomaly model; the arithmetic rules catch most such cases.
- Extraction is wrong about one time in four: every figure must be checked against its page.
- Next: a layout-aware table reader and OCR; SECP registry data obtained with permission; followed-up startup outcomes; verified fraud cases before any fraud model.
