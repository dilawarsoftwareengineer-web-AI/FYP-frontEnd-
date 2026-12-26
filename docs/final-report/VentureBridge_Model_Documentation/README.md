# Venture Bridge model documentation

| File | Component | Trained by this project? |
|---|---|---|
| [01_funding_success_model.md](01_funding_success_model.md) | Logistic regression funding-success classifier | Yes, on synthetic data |
| [02_recommendation_tfidf.md](02_recommendation_tfidf.md) | TF-IDF business-investor matching | Vectoriser fitted per request; no labels |
| [03_ocr_verification.md](03_ocr_verification.md) | Tesseract OCR with rule-based checks | No (pretrained engine) |
| [04_assistant_llm.md](04_assistant_llm.md) | Qwen2.5-0.5B-Instruct assistant | No (pretrained model) |
| [05_rule_based_components.md](05_rule_based_components.md) | Trust Score, tier, Health Score, anomaly detection | No (explicit formulas) |

All data in `data/` is synthetic or derived from synthetic data. Nothing here measures real-world accuracy.
