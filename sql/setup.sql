CREATE SCHEMA IF NOT EXISTS `vernal-etching-505605-g7.daily_analytics`
OPTIONS(location = 'asia-northeast1', description = 'PoC 日次製造分析データ');

CREATE OR REPLACE TABLE `vernal-etching-505605-g7.daily_analytics.production_daily`
PARTITION BY report_date
OPTIONS(description = '製造ライン別の日次KPI。PoC用サンプルデータ。') AS
WITH dates AS (
  SELECT report_date
  FROM UNNEST(GENERATE_DATE_ARRAY(DATE_SUB(CURRENT_DATE('Asia/Tokyo'), INTERVAL 30 DAY),
                                  DATE_SUB(CURRENT_DATE('Asia/Tokyo'), INTERVAL 1 DAY))) report_date
), lines AS (
  SELECT line_id FROM UNNEST(['Line A', 'Line B', 'Line C']) line_id
)
SELECT
  report_date,
  line_id,
  CAST(2800 + MOD(ABS(FARM_FINGERPRINT(CONCAT(CAST(report_date AS STRING), line_id))), 700)
       + IF(report_date = DATE_SUB(CURRENT_DATE('Asia/Tokyo'), INTERVAL 1 DAY) AND line_id = 'Line B', 650, 0) AS INT64) AS production_quantity,
  ROUND(1.5 + MOD(ABS(FARM_FINGERPRINT(CONCAT('defect', CAST(report_date AS STRING), line_id))), 130) / 100
       + IF(report_date = DATE_SUB(CURRENT_DATE('Asia/Tokyo'), INTERVAL 1 DAY) AND line_id = 'Line A', 2.8, 0), 2) AS defect_rate_pct,
  ROUND(82 + MOD(ABS(FARM_FINGERPRINT(CONCAT('uptime', CAST(report_date AS STRING), line_id))), 140) / 10, 1) AS uptime_rate_pct,
  CAST(20 + MOD(ABS(FARM_FINGERPRINT(CONCAT('stop', CAST(report_date AS STRING), line_id))), 70) AS INT64) AS downtime_minutes,
  ROUND(35 + MOD(ABS(FARM_FINGERPRINT(CONCAT('productivity', CAST(report_date AS STRING), line_id))), 100) / 10, 1) AS productivity_units_per_hour
FROM dates CROSS JOIN lines;

ALTER TABLE `vernal-etching-505605-g7.daily_analytics.production_daily`
ALTER COLUMN report_date SET OPTIONS(description = 'レポート対象日（日本時間）'),
ALTER COLUMN line_id SET OPTIONS(description = '生産ライン名'),
ALTER COLUMN production_quantity SET OPTIONS(description = '生産数量（個）。同義語: 生産数、製造数量、出来高'),
ALTER COLUMN defect_rate_pct SET OPTIONS(description = '不良率（%）'),
ALTER COLUMN uptime_rate_pct SET OPTIONS(description = '稼働率（%）'),
ALTER COLUMN downtime_minutes SET OPTIONS(description = '設備停止時間（分）'),
ALTER COLUMN productivity_units_per_hour SET OPTIONS(description = '生産性（1時間あたり生産数）');

