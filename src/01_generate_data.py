"""Builds a Cookie-Cats-schema dataset.

If data/cookie_cats.csv (the real Kaggle file) exists, it is used untouched.
Otherwise a synthetic replica is generated with the same schema, arm sizes
(44,700 / 45,489) and approximately the published retention rates, so the whole
pipeline runs offline. Swap in the real CSV and re-run to get real results.
"""
import os, numpy as np, pandas as pd
rng = np.random.default_rng(42)
OUT = "data/cookie_cats.csv"
if os.path.exists(OUT):
    print("Real/previous CSV found, not regenerating."); raise SystemExit
n30, n40 = 44700, 45489
n = n30 + n40
version = np.array(["gate_30"] * n30 + ["gate_40"] * n40)
rng.shuffle(version)
userid = rng.choice(np.arange(116, 9999862), size=n, replace=False)
# heavy-tailed engagement: ~4% never play after install
rounds = np.floor(np.exp(rng.normal(2.75, 1.55, n))).astype(int)
rounds[rng.random(n) < 0.044] = 0
rounds[rng.integers(0, n)] = 49854           # one extreme outlier (as in the real data)
lr = np.log1p(rounds)
treat = (version == "gate_40").astype(float)
logit1 = -1.95 + 0.62 * lr - 0.03 * treat
p1 = 1 / (1 + np.exp(-logit1))
# 7-day retention: depends on engagement; gate_40 gets a small negative shift
logit7 = -4.20 + 0.80 * lr + 0.0125 * lr ** 2 - 0.085 * treat
p7 = 1 / (1 + np.exp(-logit7))
ret1 = rng.random(n) < p1
ret7 = rng.random(n) < p7
df = pd.DataFrame({"userid": userid, "version": version, "sum_gamerounds": rounds,
                   "retention_1": ret1, "retention_7": ret7})
# pre-experiment attributes (synthetic, independent of arm) for randomisation-balance checks
attrs = pd.DataFrame({"userid": userid,
    "platform": rng.choice(["ios", "android"], n, p=[0.42, 0.58]),
    "install_week": rng.choice(["W1", "W2", "W3", "W4"], n),
    "country_tier": rng.choice(["T1", "T2", "T3"], n, p=[0.30, 0.45, 0.25])})
df.to_csv(OUT, index=False); attrs.to_csv("data/user_attributes.csv", index=False)
print(df.groupby("version")[["retention_1", "retention_7", "sum_gamerounds"]].mean())
