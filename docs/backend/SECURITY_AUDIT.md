# Security Audit (SECURITY-QA), 2026-12-07

Scope: `backend/app` (FastAPI 0.165.2), tested in-process with TestClient on a throw-away SQLite DB and synthetic users. PostgreSQL/Mongo and a deployed reverse proxy were **not** tested.

## Test suite: `backend/tests/security/`
| File | Covers |
|---|---|
| test_authz_matrix.py | Walks `app.routes` (including FastAPI 0.16x `_IncludedRouter`) and enumerates every HTTP and WS route. A declared `POLICY` table must cover every route, and a new or removed route fails `test_policy_covers_every_route`. For every non-public route it checks 401 with no session and 401 with a garbage bearer token. For every role-restricted route it checks 403 for each other role. IDOR checks cover another owner's business, analytics, charts, tier, reviews, profile versions, portfolio entries, introductions, conversations and notifications, plus investor visibility and CNIC masking. WS checks cover no cookie (4401), a tampered cookie (4401), a non-participant (4403) and a foreign Origin (4403). |
| test_csrf_jwt.py | CSRF: missing header, mismatched header, header without cookie, every mutating verb, cookie flags. JWT: tampered signature, payload role escalation, alg=none, wrong secret, correctly signed role mismatch, expired, no `exp`, stale token_version, revocation on password change, bounded lifetime, revocation on logout. |
| test_auth_abuse.py | Enumeration: login (unknown, wrong password, suspended), forgot-password, lockout response, bcrypt cost of the dummy hash. Rate limits: per-account lockout, case-insensitive lockout key, per-IP limits on login/forgot/reset/register, assistant per-user limit, reset-token brute force, single-use reset token. |
| test_input_handling.py | Uploads: wrong magic bytes, HTML posing as PDF, declared-MIME mismatch, oversize (413), empty file, invalid doc_type, six path-traversal and odd filenames, Content-Disposition injection on admin download. Mass assignment of role/tier/badge/trust_score/user_id/rating through the business, investor, register, financial, admin-user and review bodies. XSS payloads in reviews, messages and profile names (JSON-only responses with nosniff and CSP). Length bounds. No stack traces in errors. |

Command (from `backend/`):
```
.venv/Scripts/python.exe -m pytest tests/security -q -p no:cacheprovider --cov=app --cov-report=term
```
Result of the final full run: **287 passed, 1 failed, 2 xfailed** (481 s). The one failure was `test_policy_covers_every_route`. A concurrent agent had added three privacy routes (`/api/account/deletion`, `/api/account/documents/purge`, `/api/admin/privacy/deletion-requests`) during the run. I added policies for them, and the matrix rerun for those routes and the policy test gives 11 passed. A full rerun after that change was not done because the suite takes about 8 minutes. Expected result: 288 passed, 2 xfailed.

## Findings
| ID | Severity | Location | Finding | Test |
|---|---|---|---|---|
| SEC-AUD-01 | Medium | app/security/passwords.py:39 | `_DUMMY_HASH` uses bcrypt cost 4, but real hashes use `settings.bcrypt_rounds` (12 by default). A login for an unknown email therefore returns much faster than a wrong password for a real account, which lets an attacker enumerate accounts by timing. Fix: build the dummy hash with `settings.bcrypt_rounds`. | `test_dummy_hash_cost_matches_real_hash_cost` (xfail strict) |
| SEC-AUD-03 | Medium | app/auth/api.py:119 | Logout only deletes cookies. The JWT stays valid until `exp`, so a stolen token survives logout. Fix: bump `token_version` (or add a jti denylist) on logout. | `test_logout_revokes_token_server_side` (xfail strict) |
| SEC-AUD-02 | Medium (deployment) | app/core/ratelimit.py; app/assistant/api.py:25 | The login/IP and assistant rate limiters hold state in process memory. With several workers the effective limit is N times the setting, and a restart clears it. Needs Redis or another shared store in production. | behaviour tested single-process only |
| SEC-AUD-04 | Low | app/auth/api.py:98 | The per-account lockout (5 failures in 15 min) lets anyone lock a known user out, which is a targeted DoS. This is an accepted trade-off. Consider CAPTCHA or progressive delay. | `test_per_account_lockout_blocks_even_correct_password` |
| SEC-AUD-05 | Low | app/auth/api.py:30 | `_client_ip` uses `request.client.host`. Behind a reverse proxy every user shares the proxy IP, so the per-IP limit becomes global. Configure trusted proxy headers (`--proxy-headers --forwarded-allow-ips`). | none |
| SEC-AUD-06 | Low (accepted) | app/auth/api.py:82 | Register answers 409 `email_taken`, so registration reveals whether an account exists. The per-IP register limit mitigates this. | `test_register_existing_email_reveals_account_documented` |
| SEC-AUD-07 | Low | app/security/csrf.py:18 | Login and register are CSRF-exempt, which allows login CSRF. SameSite=Lax limits cross-site POST with cookies but does not prevent a forced login. | none |
| SEC-AUD-08 | Info / policy | app/analytics/api.py:17 (also ranking, visualization) | Any investor can read analytics, charts and tier for any business, including unverified ones. Confirm this is intended by the SRS (BR-5 shows only verified businesses in recommendations). | `test_idor_business_cannot_read_other_business` covers business-to-business only |
| SEC-AUD-09 | Info | app/verification/api.py:53, app/admin/api.py:97 | `original_filename` is stored as uploaded (truncated to 255) and returned in admin evidence JSON. It is never used on disk, because storage keys are random and the download uses `document-{id}`. The frontend must render it as text. | `test_upload_path_traversal_*`, `test_admin_download_does_not_echo_user_filename` |
| SEC-AUD-10 | Info | reviews and messages | XSS payloads are stored verbatim and returned only as JSON with `nosniff` and `CSP default-src 'none'`. Safety depends on the frontend escaping output: React does by default, but avoid `dangerouslySetInnerHTML`. | XSS tests |

No authorization gaps were found. All 240 matrix and IDOR checks pass on the routes present at run time. Wrong magic bytes, oversize uploads, traversal filenames and mass-assignment attempts are all rejected or ignored.

## Static analysis: bandit 1.x (`python -m bandit -r app -q`)
6 issues, all Low severity, none Medium or High:
- B105 at app/core/config.py:18: the dev default secret. Production refuses to start with it (config validation).
- B105 at app/security/passwords.py:9: false positive (the password rule text).
- B110 try/except/pass at app/database/mongo.py:94, app/database/mongo.py:156, app/jobs/service.py:263 and app/verification/dispatch.py:44. These swallow errors silently and should at least log them.

## Dependency audit: pip-audit
- `pip_audit -r requirements.txt`: no known vulnerabilities.
- `pip_audit -r requirements-ml.txt`: no known vulnerabilities.
- Installed venv: 14 advisories, all in **pip 23.2.1** itself (PYSEC-2023-228 and the PYSEC-2026-* series; fixed in 26.2). This is tooling only and not shipped. Upgrade pip in the venv and the Dockerfile.

## Coverage of the service layer (security suite only, `--cov=app`)
| Module | Cover |
|---|---|
| reviews/service.py | 100% |
| businesses/service.py | 89% |
| notifications/service.py | 89% |
| recommendation/service.py | 85% |
| messaging/service.py | 73% |
| verification/service.py | 73% |
| ranking/service.py | 70% |
| storage/service.py | 67% |
| jobs/service.py | 29% |
| analytics/service.py | 22% |
| visualization/service.py | 16% |
| **app total** | **62%** (4172 statements, 1603 missed) |

This is coverage from the security tests alone. Combined coverage with tests/core and tests/intelligence was not measured.
