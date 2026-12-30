# Remaining limitations (30 December 2026)

## Open defects

| ID | Defect | Severity | Next step |
|---|---|---|---|
| DEF-012 | Database connection pool (5 + 10 overflow) is exhausted at 100 concurrent requests; 83-89 of 300 requests fail | High | Raise the pool size in `backend/app/database/session.py` and measure again |
| DEF-013 | Feed scroll position not restored in one Chromium run (passed 5 of 5 repeats) | Low | Watch |
| DEF-014 | A reply written by the local language model takes 60-80 s | Medium | Faster hardware, smaller model or external API |
| D-4 | Expected ROI is the median of self-declared investor portfolio entries | Medium | Agree the definition |

## Not measured

- Document-verification accuracy (no labelled genuine and forged documents).
- Model accuracy on real Pakistani funding outcomes (V1 is synthetic; its F1 is below the always-positive baseline).
- Recommendation relevance (no record of investor choices).
- Business objectives BO-1 and BO-2 (no pilot), usability, availability, line coverage.
- Backup and restore drill, authenticated security scan, real Safari, physical phones, screen readers.

## Not built or not connected

- No SECP, FBR, NADRA or bank integration.
- Not deployed to a public server.
- Existing installation files are not yet migrated from disk to GridFS; moving financial records out of
  PostgreSQL has not been started.
- EasyOCR is not installed; the local vision model is off; TS-2 scoring is a preview awaiting approval.

## Documentation gaps

- Some diagrams and module text in the Final Technical Report were not re-checked against the code
  (see `Documentation_Changes.md`).
