# Documentation changes (30 December 2026)

Basis: repository revision 78b00da on branch `feature/storage-migration`, verification run `20261229T201501Z`.
The originals are unchanged in `01_Original_Backup/`; edits keep each document's own styles.

## SRS and SDS (`VentureBridge_SRS_SDS_Updated.docx`, one combined document as in the original)

| Part | Change |
|---|---|
| Chapters 1-2 | Scope, product perspective, environment, constraints, assumptions and dependencies matched to the code; new terms |
| Chapter 3 | Implementation status on every requirement; seven requirements added (FR-1.6, 3.5, 4.7, 4.8, 4.9, 8.6, 12.6); corrected behaviour for login, upload categories, OCR engine, Trust Score, badge, chat encryption, model and assistant; BR-17 added |
| Chapter 4 | New diagrams; architecture, decisions, data design and data dictionary (53 tables), security design, sprint status |
| Chapter 5 | Algorithms rewritten from the code; libraries, REST table, deployment, CI and screenshots |
| Chapter 6 | Actual results for 117 test cases, test summary, defect log, traceability matrix, objectives, limitations |
| Chapter 7 (new) | System implementation and user interface |
| Chapter 8 (new) | Project results and evaluation |
| Appendix F (new) | All 150 REST operations |

The two new chapters are numbered 7 and 8 and sit before the references.

## Final Technical Report (`VentureBridge_Final_Report_Updated.docx`)

Abstract and test figures; requirement count; storage in GridFS; worker service; assistant model and behaviour;
tier-rating defect marked fixed; database table and API tables regenerated; screenshots and diagrams replaced;
Chapter 13 and 14 results replaced or dated. The 27 December live-scenario table is kept and labelled as a record
of an earlier revision. Model graphs (Figures 23-28, 48) are unchanged because the V1 model files are unchanged.

Not redrawn: Figure 2 (component diagram), Figure 6 and the sequence diagrams for financial update and
administrator review, and the module-chapter text where no stale statement was found. These were not
re-checked line by line against the code.

## Scope document (`VentureBridge_Scope_Updated.docx`)

The approved text is unchanged. One appendix reporting implementation status was added.

## Points to check with the team or supervisor

1. **Elicitation claims.** The SRS says requirements came from interviews with founders and investors and a
   questionnaire. The repository holds no record of them. Keep the statement only if you can show that evidence.
2. **Scope version.** `Venture_Bridge_Summary_of_Changes.docx` describes a revision adding saved search alerts, a
   data room link and verified-interaction reviews. None of these is built, and they are not in either scope copy
   found (the repository PDF and `Venture_Bridge_Scope_Document_v1.1.docx`). Confirm which scope was approved. BO-7, in the v1.1 copy, is also absent from the SRS objectives.
3. **Approval and review tables** in the SRS are still blank and need the supervisor and committee.
4. **Sprint plan dates** and hosting by Alright Tech are stated as plans; the system is not deployed.

## Rebuilding

Scripts are in `07_Documentation_Audit/tools/` (`build_srs.py`, `update_report.py`, `make_deliverables.py`,
`update_and_export.ps1`). They need python-docx, openpyxl, matplotlib and Microsoft Word.
