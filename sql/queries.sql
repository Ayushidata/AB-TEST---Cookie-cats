CREATE INDEX IF NOT EXISTS idx_version ON experiment_users(version);
DROP VIEW IF EXISTS v_arm_summary;
CREATE VIEW v_arm_summary AS
SELECT version,
       COUNT(*)                      AS users,
       AVG(retention_1)              AS ret_d1,
       AVG(retention_7)              AS ret_d7,
       AVG(sum_gamerounds)           AS avg_rounds,
       SUM(sum_gamerounds = 0)       AS zero_round_users
FROM experiment_users GROUP BY version;
DROP VIEW IF EXISTS v_engagement_buckets;
CREATE VIEW v_engagement_buckets AS
SELECT version,
  CASE WHEN sum_gamerounds = 0 THEN '0'
       WHEN sum_gamerounds < 30 THEN '1-29'
       WHEN sum_gamerounds < 40 THEN '30-39'
       WHEN sum_gamerounds < 100 THEN '40-99'
       ELSE '100+' END AS rounds_bucket,
  COUNT(*) AS users, AVG(retention_1) AS ret_d1, AVG(retention_7) AS ret_d7
FROM experiment_users GROUP BY 1, 2;
