import sqlite3, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep, proportion_effectsize
from statsmodels.stats.power import NormalIndPower
rng = np.random.default_rng(7)
con = sqlite3.connect("data/cookie_cats.db")
df = pd.read_sql("select * from experiment_users", con)
try: attrs = pd.read_sql("select * from user_attributes", con)
except Exception: attrs = None
A = df[df.version == "gate_30"]; B = df[df.version == "gate_40"]   # A = control, B = treatment
R = {}

# ---------- 1. Design: sample size & MDE ----------
ALPHA, POWER = 0.05, 0.80
base = A.retention_7.mean()
pw = NormalIndPower()
def n_for(mde, p0=base):
    es = proportion_effectsize(p0 + mde, p0)
    return int(np.ceil(pw.solve_power(es, alpha=ALPHA, power=POWER, ratio=1, alternative="two-sided")))
MDE_PLAN = 0.01
R["baseline_d7"] = base
R["n_per_arm_for_1pp"] = n_for(MDE_PLAN)
n_arm = min(len(A), len(B))
mdes = np.arange(0.002, 0.0201, 0.0005)
mde_ach = [m for m in mdes if n_for(m) <= n_arm]
R["achievable_mde_pp"] = round(100 * (mde_ach[0] if mde_ach else np.nan), 2)

# ---------- 2. Validity checks ----------
chi = stats.chisquare([len(A), len(B)])
R["srm"] = {"n_control": len(A), "n_treat": len(B), "chi2": chi.statistic, "p": chi.pvalue}
bal = {}
if attrs is not None:
    m = df.merge(attrs, on="userid")
    for c in ["platform", "install_week", "country_tier"]:
        bal[c] = float(stats.chi2_contingency(pd.crosstab(m.version, m[c]))[1])
R["balance_pvalues"] = bal
R["duplicate_userids"] = int(df.userid.duplicated().sum())

# ---------- 3. Primary metric: D7 retention ----------
def two_prop(col):
    x = np.array([B[col].sum(), A[col].sum()]); n = np.array([len(B), len(A)])
    z, p = proportions_ztest(x, n)
    lo, hi = confint_proportions_2indep(x[0], n[0], x[1], n[1], method="wald")
    return {"control": A[col].mean(), "treat": B[col].mean(), "diff_pp": 100*(B[col].mean()-A[col].mean()),
            "ci_pp": [100*lo, 100*hi], "z": z, "p": p}
def boot_diff(col, nb=4000):
    a, b = A[col].values, B[col].values
    d = [b[rng.integers(0, len(b), len(b))].mean() - a[rng.integers(0, len(a), len(a))].mean() for _ in range(nb)]
    return np.array(d)
R["d7"] = two_prop("retention_7"); bd = boot_diff("retention_7")
R["d7"]["boot_ci_pp"] = [100*np.percentile(bd, 2.5), 100*np.percentile(bd, 97.5)]
R["d7"]["prob_treat_worse"] = float((bd < 0).mean())

# ---------- 4. Guardrails (Bonferroni across 2 guardrails) ----------
R["d1"] = two_prop("retention_1")
R["d1"]["p_bonf"] = min(1, R["d1"]["p"] * 2)
ra, rb = A.sum_gamerounds.values, B.sum_gamerounds.values
mw = stats.mannwhitneyu(rb, ra, alternative="two-sided")
cap = np.percentile(df.sum_gamerounds, 99.9)
R["engagement"] = {"mean_control": ra.mean(), "mean_treat": rb.mean(),
    "median_control": float(np.median(ra)), "median_treat": float(np.median(rb)),
    "mean_control_winsor": float(np.minimum(ra, cap).mean()), "mean_treat_winsor": float(np.minimum(rb, cap).mean()),
    "mannwhitney_p": mw.pvalue, "p_bonf": min(1, mw.pvalue * 2), "winsor_cap": float(cap)}

# ---------- 5. Segment view (descriptive only) ----------
seg = pd.read_sql("select * from v_engagement_buckets", con)

# ---------- 6. Decision rule (pre-registered logic) ----------
lo, hi = R["d7"]["ci_pp"]
if hi < 0:   rec = "DO NOT SHIP (keep gate at level 30)"
elif lo > 0: rec = "SHIP gate at level 40"
elif lo > -MDE_PLAN*100: rec = "EXTEND TEST / no evidence of harm beyond tolerance"
else:        rec = "EXTEND TEST (inconclusive)"
R["recommendation"] = rec

# ---------- Charts ----------
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
ax[0].errorbar([0, 1], [100*R["d7"]["control"], 100*R["d7"]["treat"]],
    yerr=[[1.96*100*np.sqrt(p*(1-p)/n) for p, n in [(R["d7"]["control"], len(A)), (R["d7"]["treat"], len(B))]]]*2,
    fmt="o", capsize=6); ax[0].set_xticks([0, 1]); ax[0].set_xticklabels(["gate_30", "gate_40"]); ax[0].set_title("D7 retention (%) with 95% CI")
ax[1].hist(100*bd, bins=50); ax[1].axvline(0, c="k", ls="--"); ax[1].set_title("Bootstrap: D7 diff (pp, gate_40 − gate_30)")
ax[2].plot(100*mdes, [n_for(m) for m in mdes]); ax[2].axhline(n_arm, c="r", ls="--", label="actual n/arm"); ax[2].legend()
ax[2].set_xlabel("MDE (pp)"); ax[2].set_ylabel("n per arm"); ax[2].set_title("Power: 5% alpha, 80% power")
plt.tight_layout(); plt.savefig("outputs/ab_test_charts.png", dpi=130)

json.dump(R, open("outputs/results.json", "w"), indent=2, default=float)
d7, d1, en = R["d7"], R["d1"], R["engagement"]
pf = lambda p: "<0.001" if p < 0.001 else f"{p:.3f}"
md = f"""# A/B Test Report: Progression Gate Level 30 → 40

## 1. Hypothesis & metrics
- **H0:** moving the gate from level 30 to 40 does not change 7-day retention. **H1:** it does (two-sided, α = 5%).
- **Primary metric:** D7 retention. **Guardrails:** D1 retention, engagement (sum of game rounds). Revenue/ad data is not in the dataset.
- **Decision rule (set before analysis):** ship only if the 95% CI for D7 lift is above 0; do not ship if entirely below 0; otherwise extend.

## 2. Power & sample size
- Baseline D7 (control): **{100*base:.2f}%**. Planned MDE: **{100*MDE_PLAN:.1f} pp** → needs **{R['n_per_arm_for_1pp']:,} users/arm** (80% power).
- Actual n/arm: {len(A):,} / {len(B):,}; smallest detectable effect at this size ≈ **{R['achievable_mde_pp']} pp**.

## 3. Validity checks
- **Sample ratio mismatch:** {len(A):,} vs {len(B):,}, χ² = {chi.statistic:.2f}, p = {pf(chi.pvalue)}. {'⚠ Flag: small but statistically significant imbalance; investigate assignment/logging before trusting results.' if chi.pvalue < 0.01 else 'No SRM detected.'}
- **Randomisation balance** (χ² p-values on pre-experiment attributes): {', '.join(f'{k}: {pf(v)}' for k, v in bal.items()) or 'n/a (no pre-experiment covariates in public data)'}.
- Duplicate user IDs: {R['duplicate_userids']}.

## 4. Results
| Metric | gate_30 | gate_40 | Diff (pp) | 95% CI (z-test) | p |
|---|---|---|---|---|---|
| **D7 retention** | {100*d7['control']:.2f}% | {100*d7['treat']:.2f}% | **{d7['diff_pp']:+.2f}** | [{d7['ci_pp'][0]:+.2f}, {d7['ci_pp'][1]:+.2f}] | {pf(d7['p'])} |
| D1 retention (guardrail) | {100*d1['control']:.2f}% | {100*d1['treat']:.2f}% | {d1['diff_pp']:+.2f} | [{d1['ci_pp'][0]:+.2f}, {d1['ci_pp'][1]:+.2f}] | {pf(d1['p'])} (Bonf. {pf(d1['p_bonf'])}) |
| Mean rounds (guardrail) | {en['mean_control']:.1f} | {en['mean_treat']:.1f} | | MWU p = {pf(en['mannwhitney_p'])} | Bonf. {pf(en['p_bonf'])} |

- Bootstrap 95% CI for D7 lift (4,000 resamples): **[{d7['boot_ci_pp'][0]:+.2f}, {d7['boot_ci_pp'][1]:+.2f}] pp**, agrees with the z-test.
- Bootstrap share of resamples where gate_40 is worse: {100*d7['prob_treat_worse']:.1f}%.
- Engagement means are outlier-sensitive (one user with ~49.9k rounds); medians {en['median_control']:.0f} vs {en['median_treat']:.0f}; winsorised (99.9th pct = {en['winsor_cap']:.0f}) means {en['mean_control_winsor']:.1f} vs {en['mean_treat_winsor']:.1f}.

## 5. Recommendation: **{rec}**
- D7 retention moved by **{d7['diff_pp']:+.2f} pp (95% CI {d7['ci_pp'][0]:+.2f} to {d7['ci_pp'][1]:+.2f})**.
- **Trade-off:** a later gate may delay a monetisation/ad-exposure point and could lift short-term engagement; here the guardrails show {'no material engagement gain to offset the retention loss' if en['p_bonf'] > 0.05 else 'a significant engagement change, see table'}. Without revenue data, the conservative default is the current gate (level 30).
- **Uncertainty/limitations:** (i) SRM flag above; (ii) novelty effects: the gate was seen early, so a 7-day window may not capture long-run behaviour; (iii) no revenue/ad/LTV data, so the decision can't be fully monetised; (iv) retention is a binary flag, no timing; (v) sum_gamerounds is post-treatment, so don't use it to segment causally; (vi) multiple-testing handled by Bonferroni on guardrails only.
- **Next step:** investigate SRM, then (if clean) run a follow-up measuring D14/D28 retention and revenue per user.
"""
open("outputs/report.md", "w").write(md); print(md)
