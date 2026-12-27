# V3 evaluation report

Figures from `backend/ml/artifacts/v3/*`, produced on 2026-12-27.

## Model 1: business credibility (unsupervised)
- **Data:** 2,079 company-years, 502 companies (PSX panel 2019 to 2023). Split by company: 1,245 / 419 / 415 rows (301 / 100 / 101 companies).
- **No labels exist**, so there is no accuracy, F1 or ROC-AUC. Detection is measured on deliberately altered figures, which are not real misreporting.

Validation (used to choose the method):

| Method | Flags unaltered | Mean detection |
| --- | --- | --- |
| Robust z-score | 3.8% | 0.206 |
| Isolation Forest | 5.0% | 0.425 |
| **Local Outlier Factor (chosen)** | 5.0% | **0.585** |

Test, chosen model:

| Alteration | Model | Arithmetic rules |
| --- | --- | --- |
| Unaltered (false flags) | 6.5% | 3.1% |
| Sales ×10 | 72.8% | 2.4% |
| Profit ×8 | 71.8% | 71.1% |
| Equity ×3 | 6.5% | 76.9% |
| Assets ×0.1 | 63.6% | 89.2% |
| Profit sign flipped | 70.1% | 4.3% |

The model and the rules catch different errors, so both are reported. **Status: experimental.**

## Model 2: funding prediction
Target: another announced funding event within 365 days. 79 events, 68 observable, **6 positives**, 62 startups. Below the preset minimum of 200 observations and 50 positives. **Not trained; no artifact, metric or probability.** 8.8% of observable announcements were followed by another; that describes announcements, not any business's chance.

## Model 3: document intelligence
Rules, not a trained model. A value is correct within 1% of the Zenodo panel or psx-financials. FY2020 reports were used to write the rules; FY2023 and FY2024 are the test set.

| | Baseline, development | **Improved, development** | Baseline, test | **Improved, test** |
| --- | --- | --- | --- | --- |
| Reference values | 110 | 110 | 109 | 109 |
| Found (coverage) | 76.4% | 80.0% | 79.8% | **84.4%** |
| Exact numerical accuracy of found (precision) | 0.12 | 0.80 | 0.23 | **0.76** |
| Correct of all (recall) | 0.09 | 0.64 | 0.18 | **0.64** |

Test by item (correct / reference): revenue 17/22, profit after tax 14/22, profit before tax 12/18, total assets 14/21, equity 12/23, gross profit 1/3.

- All 24 documents were processed without a crash.
- **Honesty note:** the test set was scored once with an unfinished version (precision 0.25) before the final fixes. The fixes came from development reports, but the test set is no longer perfectly unseen.
- The references are third-party compilations, so some "errors" may be theirs.
- OCR was not evaluated (no Tesseract on the training machine, and the extractor does not call it).
