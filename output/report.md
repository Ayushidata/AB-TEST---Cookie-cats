# A/B Test Report: Progression Gate Level 30 → 40

## 1. Hypothesis & metrics
- **H0:** moving the gate from level 30 to 40 does not change 7-day retention. **H1:** it does (two-sided, α = 5%).
- **Primary metric:** D7 retention. **Guardrails:** D1 retention, engagement (sum of game rounds). Revenue/ad data is not in the dataset.
- **Decision rule (set before analysis):** ship only if the 95% CI for D7 lift is above 0; do not ship if entirely below 0; otherwise extend.

## 2. Power & sample size
- Baseline D7 (control): **18.77%**. Planned MDE: **1.0 pp** → needs **24,417 users/arm** (80% power).
- Actual n/arm: 44,700 / 45,489; smallest detectable effect at this size ≈ **0.75 pp**.

## 3. Validity checks
- **Sample ratio mismatch:** 44,700 vs 45,489, χ² = 6.90, p = 0.009. ⚠ Flag: small but statistically significant imbalance; investigate assignment/logging before trusting results.
- **Randomisation balance** (χ² p-values on pre-experiment attributes): platform: 0.328, install_week: 0.783, country_tier: 0.144.
- Duplicate user IDs: 0.

## 4. Results
| Metric | gate_30 | gate_40 | Diff (pp) | 95% CI (z-test) | p |
|---|---|---|---|---|---|
| **D7 retention** | 18.77% | 18.10% | **-0.67** | [-1.17, -0.16] | 0.010 |
| D1 retention (guardrail) | 44.38% | 43.92% | -0.46 | [-1.11, +0.19] | 0.164 (Bonf. 0.329) |
| Mean rounds (guardrail) | 50.0 | 51.4 | | MWU p = 0.656 | Bonf. 1.000 |

- Bootstrap 95% CI for D7 lift (4,000 resamples): **[-1.17, -0.17] pp**, agrees with the z-test.
- Bootstrap share of resamples where gate_40 is worse: 99.6%.
- Engagement means are outlier-sensitive (one user with ~49.9k rounds); medians 14 vs 14; winsorised (99.9th pct = 1920) means 48.4 vs 48.0.

## 5. Recommendation: **DO NOT SHIP (keep gate at level 30)**
- D7 retention moved by **-0.67 pp (95% CI -1.17 to -0.16)**.
- **Trade-off:** a later gate may delay a monetisation/ad-exposure point and could lift short-term engagement; here the guardrails show no material engagement gain to offset the retention loss. Without revenue data, the conservative default is the current gate (level 30).
- **Uncertainty/limitations:** (i) SRM flag above; (ii) novelty effects: the gate was seen early, so a 7-day window may not capture long-run behaviour; (iii) no revenue/ad/LTV data, so the decision can't be fully monetised; (iv) retention is a binary flag, no timing; (v) sum_gamerounds is post-treatment, so don't use it to segment causally; (vi) multiple-testing handled by Bonferroni on guardrails only.
- **Next step:** investigate SRM, then (if clean) run a follow-up measuring D14/D28 retention and revenue per user.
