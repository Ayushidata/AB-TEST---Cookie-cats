import sqlite3, pandas as pd, os
os.makedirs("data", exist_ok=True)
con = sqlite3.connect("data/cookie_cats.db")
df = pd.read_csv("data/cookie_cats.csv")
df[["retention_1", "retention_7"]] = df[["retention_1", "retention_7"]].astype(int)
df.to_sql("experiment_users", con, if_exists="replace", index=False)
if os.path.exists("data/user_attributes.csv"):
    pd.read_csv("data/user_attributes.csv").to_sql("user_attributes", con, if_exists="replace", index=False)
con.executescript(open("sql/queries.sql").read())
con.commit()
for t in ["experiment_users", "user_attributes", "v_arm_summary", "v_engagement_buckets"]:
    try: print(t, con.execute(f"select count(*) from {t}").fetchone()[0])
    except Exception as e: print(t, "n/a", e)
