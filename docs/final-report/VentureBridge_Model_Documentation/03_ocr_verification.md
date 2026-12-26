# OCR document verification

Source: `backend/app/verification/engine.py`. Tesseract 5.5.0 is used pretrained; EasyOCR is an optional fallback that was not installed.

## Pipeline
Type and signature check, grayscale, denoise and adaptive threshold (OpenCV), Tesseract, regular-expression field extraction, Levenshtein similarity and pattern rules, then `Trust = round(100*(0.45*S + 0.35*V + 0.20*C))`. Any fraud indicator keeps the badge Pending for an administrator.

## Evaluation data
Twelve synthetic documents (registration, tax and CNIC, each as clean PNG, rotated noisy JPEG, low-resolution PNG and PDF) from `backend/tests/fixtures/generate_synthetic_docs.py`. Ground truth: `data/ocr_ground_truth.json`.

## Results (`data/ocr_evaluation_results.json`)
| Variant | Fields correct |
|---|---|
| Clean PNG | 12/12 |
| Noisy rotated JPEG | 12/12 |
| PDF | 12/12 |
| Low-resolution PNG | 5/12 |
| Overall | 41/48 (85.4%) |

The evaluation reports the engine result before the fraud-hold rule. These documents are computer generated, so the figures are an upper bound and say nothing about photographs of real certificates.

## Reproduce
In `backend/`, on a host with Tesseract: `python -m ml.ocr_evaluation tests/fixtures/synthetic_docs out.json`
