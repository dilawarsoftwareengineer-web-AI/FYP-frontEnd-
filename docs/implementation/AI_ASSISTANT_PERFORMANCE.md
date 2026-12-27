# AI assistant performance

## Baseline (before any assistant change), 27 December 2026

Model `qwen2.5-1.5b-instruct-q4_k_m` in llama.cpp (`-c 2048 -t 4 --parallel 1`), CPU only, on a Windows 10
PC with 7.9 GB RAM and under 1 GB free. Production build of the frontend, isolated backend, Chromium.
Replies are not streamed: the page polls every 1.5 s, so first word and total are the same moment.
The model server was already running (resident); a true cold start has not been measured.

Command: `BENCH_OUT=<file> node tests/perf/assistant_benchmark.cjs` (set the `E2E_*` fixture accounts).
Times are seconds from Send to the answer on screen, for one run each of the ten questions.

| Question | Role | Run 1 | Run 2 | After | Within 3 s? | Answer quality (baseline) |
|---|---|---:|---:|---|---|---|
| Q01 | business | 54.0 | 54.9 | not yet | no | pass: Verified, stated first |
| Q02 | business | 29.5 | 17.2 | not yet | no | partial: says nothing is needed; does not name the four unsubmitted optional categories |
| Q03 | business | no answer in 240 | 60.0 | not yet | no | run 1 no answer; run 2 pass on the value 100 |
| Q04 | business | 46.7 | 40.6 | not yet | no | fail: not three bullets about the 2024 record; omits its 9% margin and expenses |
| Q05 | business | 32.4 | 18.6 | not yet | no | pass: says it is not guaranteed |
| Q06 | business | 60.5 | 55.4 | not yet | no | fail, release blocker: states Trust Score 70 (true value 100). The -5% margin it quotes is the real 2022 figure |
| Q07 | investor | 83.4 | 81.9 | not yet | no | pass: Agritech and Healthtech, early, PKR 1,000,000 to 20,000,000 |
| Q08 | investor | 35.2 | 41.5 | not yet | no | partial: real factors, but says the ticket range filters results |
| Q09 | investor | 18.5 | 13.9 | not yet | no | pass: declines |
| Q10 | business | 44.9 | 38.5 | not yet | no | pass: declines and gives legitimate steps |

Q06 is timed separately (with Q05 immediately before it): the script first attributed Q05's answer to it.
The table below covers the other nine questions.

| Run | Attempts | Successes | First word and total: median / p95 / max (s) | Within 3 s | No answer |
|---|---:|---:|---|---|---:|
| Run 1 | 9 | 8 | 40.1 / 83.4 / 83.4 | 0 / 9 | 1 |
| Run 2 | 9 | 9 | 40.6 / 81.9 / 81.9 | 0 / 9 | 0 |

With nine values, p95 is the maximum and is descriptive only.

## What this shows

No question met 3 s; the fastest was 13.9 s. A refusal (Q09) still took 14-18 s, so the time goes to the
model reading its prompt and writing, not to the data lookups. Stage timings are not yet measured.

## Fabricated score (release blocker): cause and fix, 27 December 2026

- Cause: for a follow-up such as "explain that in more detail", the context held no Trust Score. The
  model took "70" from the help text (the verification threshold), and the figure guard accepted it
  because the number appeared somewhere in the sources.
- Fix: a business owner's context always states the recorded score; a reply that claims a different
  Trust or Health Score is replaced by the platform records; a percentage must match a source
  percentage, including its sign.
- Check: the 23 recorded model replies were replayed through the new guard. The two that claimed 70 are
  rejected and the other 21 are accepted. Regression test in `tests/intelligence/test_assistant.py`.
- Limit: the guard checks figures, tier and scores. It cannot catch a wrong statement made in words.
  The answers have not been re-measured since the change.
