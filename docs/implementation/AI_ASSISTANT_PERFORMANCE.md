# AI assistant performance

## Baseline (before any assistant change), 27 December 2026

Model `qwen2.5-1.5b-instruct-q4_k_m` in llama.cpp (`-c 2048 -t 4 --parallel 1`), CPU only, on a Windows 10
PC with 7.9 GB RAM and under 1 GB free. Production build of the frontend, isolated backend, Chromium.
Replies are not streamed: the page polls every 1.5 s, so first word and total are the same moment.
The model server was already running (resident); a true cold start has not been measured.

Command: `BENCH_OUT=<file> node tests/perf/assistant_benchmark.cjs` (set the `E2E_*` fixture accounts).
Times are seconds from Send to the answer on screen, for one run each of the ten questions.

| Question | Role | Run 1 | Run 2 | After, runs 1 / 2 | Within 3 s now? | Answer quality (baseline) |
|---|---|---:|---:|---|---|---|
| Q01 | business | 54.0 | 54.9 | 1.7 / 1.2 | **yes** (after) | pass: Verified, stated first |
| Q02 | business | 29.5 | 17.2 | 2.2 / 0.2 | **yes** (after) | partial: says nothing is needed; does not name the four unsubmitted optional categories |
| Q03 | business | no answer in 240 | 60.0 | 1.3 / 0.2 | **yes** (after) | run 1 no answer; run 2 pass on the value 100 |
| Q04 | business | 46.7 | 40.6 | 2.5 / 1.1 | **yes** (after) | fail: not three bullets about the 2024 record; omits its 9% margin and expenses |
| Q05 | business | 32.4 | 18.6 | 1.4 / 1.2 | **yes** (after) | pass: says it is not guaranteed |
| Q06 | business | 60.5 | 55.4 | 79.3 / 60.2 | no | fail, release blocker: states Trust Score 70 (true value 100). The -5% margin it quotes is the real 2022 figure |
| Q07 | investor | 83.4 | 81.9 | 1.3 / 1.5 | **yes** (after) | pass: Agritech and Healthtech, early, PKR 1,000,000 to 20,000,000 |
| Q08 | investor | 35.2 | 41.5 | 1.1 / 1.1 | **yes** (after) | partial: real factors, but says the ticket range filters results |
| Q09 | investor | 18.5 | 13.9 | 1.2 / 1.1 | **yes** (after) | pass: declines |
| Q10 | business | 44.9 | 38.5 | 1.3 / 1.4 | **yes** (after) | pass: declines and gives legitimate steps |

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

## After the changes, 27 December 2026

Same PC, model, questions and script; production build; two passes on the final code. Three changes:

1. **Direct answers** (`app/assistant/direct.py`): record lookups and fixed refusals are answered from
   the records without the model, and the screen says so. Only a whole question that matches is
   answered this way.
2. **Streaming**: a model reply appears a sentence at a time, and only sentences that pass the guard.
3. **Guard**: a different score or verification status from the recorded one, or a percentage not in the
   sources, replaces the reply with the platform records.

| Route | Attempts | First word: median / max (s) | Full answer: median / max (s) | Within 3 s |
|---|---:|---|---|---|
| Direct from records | 18 | 1.2 / 2.5 | 1.2 / 2.5 | 18 / 18 |
| Language model | 2 | 28.3 / 49.1 | 69.8 / 79.3 | 0 / 2 |

**Read this with care.** The patterns were written for common record questions, and nine of them are in
this benchmark. A question worded differently goes to the model and takes as long as before. The
benchmark therefore does not show that the assistant in general answers within 3 s. It does not.

Quality on the final runs: Q01-Q05 and Q07-Q10 are correct record answers. Q06 is **partial**: the
figures and status are right, but the answer stops before the two next steps it was asked for, because
replies are capped at 160 tokens (`ASSISTANT_MAX_TOKENS`). An earlier after-change run stated the badge
was pending when it was verified; that led to the status check, and it did not recur in the two final
runs. Two runs are too few to say it cannot. Q02 gained the list of unsubmitted optional categories
after the timing runs.

One follow-up in an earlier run exceeded the 90 s limit and fell back to the records.

## Why the model cannot meet 3 s here

Measured directly on 2 physical cores: with the fixed prompt already cached, reading a new question's
records took 6.5 to 7 s before the first word, and writing ran at about 2 to 4 tokens per second.

## Options (your decision; nothing has been changed)

| Option | Effect | Cost and risk |
|---|---|---|
| A. Keep the current model, add more direct answers | Common questions stay near 1 s | Free-form questions stay at 45-90 s |
| B. A smaller local model | Perhaps about twice as fast; still unlikely to meet 3 s | Free; weaker answers; must be benchmarked |
| C. A hosted model API | First word usually within a few seconds | Per-use charge; questions and the user's figures leave this PC, which needs your approval |
| D. Run the current model on a stronger PC or GPU | Large speed-up, same answers and privacy | Hardware or hosting cost |

## Stop

A reply being written has a Stop button (`POST /api/assistant/messages/{id}/stop`). Sentences already
shown stay, marked "Stopped.", and Retry is offered. The model is told to stop when its next token
arrives, so reading the prompt cannot be interrupted. Added after the timing runs.
