-- USED BY: automations/05-forecasting-suite/weekly_tracker.py
-- Average days-in-stage and current dwell time. Flags deals that have been in their current stage longer than 1.5x the segment median (early slip signal).

WITH stage_durations AS (
  SELECT
    oh.opportunity_id,
    o.account_segment,
    oh.new_stage_name AS stage,
    oh.created_date   AS entered_at,
    LEAD(oh.created_date) OVER (PARTITION BY oh.opportunity_id ORDER BY oh.created_date) AS exited_at
  FROM opportunity_history oh
  JOIN opportunities o ON o.id = oh.opportunity_id
),
durations_with_days AS (
  SELECT
    opportunity_id,
    account_segment,
    stage,
    EXTRACT(EPOCH FROM (COALESCE(exited_at, NOW()) - entered_at)) / 86400.0 AS days_in_stage
  FROM stage_durations
),
segment_medians AS (
  SELECT
    account_segment,
    stage,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY days_in_stage) AS median_days
  FROM durations_with_days
  WHERE days_in_stage > 0
  GROUP BY 1, 2
)
SELECT
  o.id                                                           AS opportunity_id,
  o.name,
  o.account_segment,
  o.stage_name,
  o.amount,
  o.close_date,
  ROUND(
    EXTRACT(EPOCH FROM (NOW() - o.stage_entered_at)) / 86400.0, 1
  )                                                              AS current_dwell_days,
  ROUND(sm.median_days, 1)                                       AS segment_median_days,
  CASE
    WHEN EXTRACT(EPOCH FROM (NOW() - o.stage_entered_at)) / 86400.0 > sm.median_days * 1.5
    THEN 'SLIP_RISK'
    ELSE 'ON_TRACK'
  END                                                            AS velocity_flag
FROM opportunities o
LEFT JOIN segment_medians sm
  ON sm.account_segment = o.account_segment
 AND sm.stage = o.stage_name
WHERE o.is_closed = FALSE
ORDER BY o.amount DESC;
