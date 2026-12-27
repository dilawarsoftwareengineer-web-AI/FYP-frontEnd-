# Pakistani business data: collection, processing and V3 training

Date of retrieval and training: 2026-12-27. All V3 work is experimental.

## 1. Outcome

| Component | Result |
| --- | --- |
| Business credibility | Trained: unsupervised Local Outlier Factor on 2,079 company-years, plus arithmetic rules. Not a fraud classifier |
| Funding prediction | **Not trained**: 6 positive cases |
| Document intelligence | Rule-based, not trained: test precision 0.76, recall 0.64 on 24 annual reports |

V3 cannot be compared with v1 or v2: the data, targets and tasks differ.

## 2. Exclusion of the World Bank Enterprise Survey
The survey was excluded by project decision. None of its business records were ever downloaded or trained on. Codebook and questionnaire copies made earlier, their derived table, the code that read them and their entries in the source lists were removed from the project's working files.

## 3. Sources and sizes
Five sources are used; four are structured datasets (PSX panel 2,666 rows, psx-financials 2,492 facts, DropMarkaz 79 events, Startup Census 553 rows) plus 24 annual reports (6,508 pages). Details, licences and the sources that refused access: `docs/data/PAKISTAN_DATASET_INVENTORY.md`.

SECP, the first choice, was not collected: it refuses automated requests and states that its content is not for AI training.

## 4. Cleaning
`docs/data/DATA_CLEANING_AND_PROVENANCE.md`. Main removals: 413 unusable rows from the PSX panel, 120 empty census rows, and the damaged PSXpert source altogether.

## 5. Training and evaluation
Full tables: `reports/model_evaluation/V3_EVALUATION_REPORT.md`. Design: `docs/architecture/V3_ARCHITECTURE.md`.

## 6. Limitations
- Listed companies are not typical small businesses.
- No verified fraud, credibility or funding-outcome labels for Pakistan were found.
- Anomaly detection was measured only on artificial alterations.
- Extraction errors are common enough that a person must check every figure.
- Census licence is not stated; annual reports are copyrighted. Neither is in the repository.

## 7. Status
Experimental. Shown to business owners and administrators in a separate, labelled section. It changes no score, badge, tier or ranking.
