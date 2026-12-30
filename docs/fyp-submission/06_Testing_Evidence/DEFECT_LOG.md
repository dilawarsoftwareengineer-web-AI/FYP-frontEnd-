# Defect log (audit from 2026-12-28)

| ID | Reproduction | Expected / actual | Root cause | Fix | Regression test | Retest |
|---|---|---|---|---|---|---|
| D001 | A NUL byte in any free-text field, query or JSON body | refused (422) / **500 on PostgreSQL** (profile name), silently stored on SQLite | nothing rejected it first | `app/core/input_guard.py` refuses it before the route | `tests/fields` (NUL cases), `test_input_guard.py` | pass (SQLite and PostgreSQL) |
| D002 | Business name, reason, note, statement and other required text made only of spaces | refused / **200, stored empty** | length was checked before trimming | request models trim before the length check (passwords are not trimmed) | `tests/fields` | pass |
| D003 | Run a test module that imports the app before its suite's `conftest` | temporary database / **the configured database, which fixtures then drop** | environment set in per-suite conftests only | `backend/tests/__init__.py` always sets a temporary database | `tests/test_database_isolation.py` | pass |
| D004 | Two admins open one case; the second decides after the first | second refused / **first decision silently overwritten** | the document fingerprint does not change when someone decides | `seen_decision` on the override, sent by the admin screen; 409 `stale_decision` | `tests/scope` `test_m12_fe02_...` | pass |
| D005 | `?page=` or `?offset=` with a huge number on search, lists and admin queues | 422 / **500** | no upper bound | upper bounds on `page`, `offset`, `actor` | `tests/fields` query sweep | pass |
| D006 | An id beyond 64 bits in a URL, about 36 routes | 422 / **500** | the database driver overflows | refused by the input guard | `tests/fields` path sweep, `test_input_guard.py` | pass |
| D007 | Accepted but impossible values: customers beyond the column size, investment year or official list date in the future, `true` as a star rating, unknown reason code on a batch, past "next check" date on a rejected exemption | refused / **accepted or 500** | missing bounds | bounds and validators on each field | `tests/fields` | pass |
| D008 | Discover or admin business list, filter by sector, for a business stored as "Agritech" | can be filtered to / **sector not offered** | the dropdowns used only the form's fixed list; `/api/sectors` existed but nothing called it | `use-sector-options.ts` adds the stored sectors | `e2e/specs/11-search-timing.spec.ts` | pass |
| D009 | Download the fundability report or a chart image | readable years and runway / **years shown as 2023.25; runway (months) drawn on the rupee axis, so it looked like zero** | default tick spacing; one shared axis | whole-year ticks, separate month axis, plain number format | `tests/scope` `test_m10_fe05_chart_images_...` | pass |
| D010 | Investor searches or sorts the Discovery Feed, opens a business, goes back | same list / **search, sort and page reset; the back link went to Discover** | feed state was held only in the component | state kept in the address; the back link returns to the list last viewed | `e2e/specs/12-investor-journey.spec.ts` | pass |
| D011 | Type a search, then change the sort at once (Discovery Feed; same code on Browse Businesses and Investors) | both kept / **the second change dropped the search from the address, so Back and reload lost it** | the new address was built from a stale `useSearchParams` snapshot | `src/lib/url-query.ts`: build from `window.location` and `history.replaceState` | `e2e/specs/12-investor-journey.spec.ts` (both values in one assertion); found by it on Firefox and WebKit (run 20261228T054615Z) | pass on all three browsers (run 20261228T081927Z) |

While finding D003, my own new tests dropped the tables in the git-ignored scratch file `backend/venturebridge.db`
of the audit worktree. The database in the main project folder was not touched.

## Intermittent browser failures (FLAKY, not fixed)

WebKit on the two-core test laptop: one full run failed W20 (download event) and the 390 px and 768 px
dashboard tests; the next run of WebKit alone passed all three and failed W15 (chat) instead. Every one ran out of
the 60-second test budget or waited on an event inside it, and each passed in other runs of the same code. No
timeout was raised and no retry was added. Treat a single WebKit failure as something to rerun and, if it repeats,
to investigate.
The final run on 2026-12-28 (20261228T035222Z) passed all 95 WebKit tests.
Run 20261228T054615Z failed two WebKit dashboard tests (360 px: no `main` within 10 s; 1920 px: 60 s test budget). Its third WebKit failure was D011, a real defect.

**Latest (29 December).** Full run 20261228T081927Z: WebKit 94 passed, W15 failed (60 s budget while unlocking a
chat). A WebKit-only rerun failed W15 again and also the chat test in `12-investor-journey.spec.ts`: delivery
measured 13.5 s against the 2 s target. The same check passed on WebKit in the full run, and on Chromium and
Firefox. The rerun's trace shows WebKit slow throughout on this PC (sign-in click 4 s, unlock click 6 s, send
click 10 s). No messaging code changed. M08-FE03 stays **FAILED** in the matrix: the 2 s target is not reliably
met on WebKit on this machine, and it has not been tried on faster hardware or real Safari.
