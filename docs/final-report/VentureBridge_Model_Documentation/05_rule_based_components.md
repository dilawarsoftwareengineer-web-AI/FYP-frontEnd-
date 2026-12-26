# Rule-based and statistical components

None of these is machine learning. Weights and thresholds are design values, not calibrated on real data.

## Trust Score (`verification/engine.py`)
`Trust = round(100*(0.45*S + 0.35*V + 0.20*C))` where S = mean field similarity, V = share of pattern rules passed, C = readable documents / 3 (at most 1). Verified needs a score of 70 or more, three readable documents and no fraud indicator.

## Tier (`ranking/tiering.py`)
Verified businesses only. `TS = 0.35*R + 0.30*G + 0.15*Ag + 0.10*Tr + 0.10*Q`, with R = min(1, revenue/50,000,000), G = min(1, max(0, CAGR)/0.5), Ag = min(1, age/5), Tr = trust/100, Q = average rating/5 when at least 3 reviews are counted, else 0.5. Fewer than 2 years of data gives Tier 3; TS >= 0.70 with 3 or more years gives Tier 1; TS >= 0.40 gives Tier 2; otherwise Tier 3. Constants can be changed with `TIER_*` variables.

## Health Score (`analytics/metrics.py`)
`Health = round(100*(0.35*g + 0.25*cg + 0.25*st + 0.15*f))`; g and cg = growth/0.5 capped to 0-1; margin part m = margin/0.20 capped to 0-1; st = m (established) or 0.5*m + 0.5*min(1, runway/18) (startup); f = 1 with previous funding, else 0.3.

## Risk and runway
Low if p >= 0.80, Moderate if 0.50 <= p < 0.80, High otherwise. Runway = cash balance / monthly expenses.

## Anomaly detection (`verification/anomaly.py`)
Revenue growth, profit margin and revenue per customer are compared with verified peers of the same sector (all sectors if fewer than 10): |z| > 3 medium, |z| > 4 high. A year-on-year revenue increase above 300% raises a medium alert. Alerts go to administrators and never change a badge.
