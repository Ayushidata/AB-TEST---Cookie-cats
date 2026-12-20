# A/B Test: Cookie Cats gate 30 → 40 (retention experiment)
SQLite database + Python analysis. Run in order from this folder:
```
pip install pandas numpy scipy statsmodels matplotlib
python src/01_generate_data.py   # skipped automatically if data/cookie_cats.csv (real Kaggle file) exists
python src/02_build_db.py        # → data/cookie_cats.db (tables + views from sql/queries.sql)
python src/03_analysis.py        # → outputs/report.md, results.json, ab_test_charts.png
```
**Data note:** the bundled CSV is a synthetic replica of the public Cookie Cats schema (same arm sizes, approx. published retention rates).
To use the real data, download `cookie_cats.csv` from Kaggle into `data/`, delete `data/user_attributes.csv`
(balance checks then skip) and rerun. **Quote the numbers from the real-data run on your CV.**

DB: `experiment_users`, `user_attributes` (synthetic pre-experiment covariates), views `v_arm_summary`, `v_engagement_buckets`.
