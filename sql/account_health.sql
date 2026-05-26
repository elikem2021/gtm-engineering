-- USED BY: automations/07-reporting-automation (QBR generator) and 05-forecasting-suite/renewal_risk_model.py
-- Composite account health score, 0-100. Higher is healthier.
-- Three weighted dimensions: product adoption (45%), support load (25%), commercial signal (30%).

WITH usage_90d AS (
  SELECT
    account_id,
    COUNT(DISTINCT user_id)                                       AS active_users_90d,
    COUNT(DISTINCT event_date)                                    AS active_days_90d,
    SUM(CASE WHEN event_name = 'sbom_export' THEN 1 ELSE 0 END)   AS sbom_exports_90d,
    SUM(CASE WHEN event_name = 'policy_violation' THEN 1 ELSE 0 END) AS policy_violations_90d
  FROM product_events
  WHERE event_date >= CURRENT_DATE - INTERVAL '90 days'
  GROUP BY 1
),
support_90d AS (
  SELECT
    account_id,
    COUNT(*) FILTER (WHERE priority IN ('P1','P2'))               AS p1_p2_tickets,
    AVG(EXTRACT(EPOCH FROM (resolved_at - created_at))/3600.0)    AS avg_resolution_hours,
    AVG(csat_score)                                               AS avg_csat
  FROM zendesk_tickets
  WHERE created_at >= CURRENT_DATE - INTERVAL '90 days'
  GROUP BY 1
),
commercial AS (
  SELECT
    a.id                                                          AS account_id,
    a.arr,
    a.renewal_date,
    DATE_PART('day', a.renewal_date - CURRENT_DATE)               AS days_to_renewal,
    EXISTS (
      SELECT 1 FROM opportunities o
      WHERE o.account_id = a.id AND o.stage_name = 'Closed Won'
        AND o.close_date >= CURRENT_DATE - INTERVAL '180 days'
    )                                                             AS expansion_last_180d
  FROM accounts a
)
SELECT
  c.account_id,
  c.arr,
  c.renewal_date,
  -- Product adoption (0-45)
  LEAST(45, ROUND(
      (COALESCE(u.active_users_90d, 0)::numeric / NULLIF(a.seats_purchased, 0)) * 20 -- breadth
    + LEAST(15, COALESCE(u.active_days_90d, 0) * 0.2)                                -- frequency
    + LEAST(10, COALESCE(u.sbom_exports_90d, 0) * 0.5)                               -- key action
  ))                                                              AS score_adoption,
  -- Support load (0-25): inverted — fewer P1/P2 is better
  GREATEST(0, 25 - COALESCE(s.p1_p2_tickets, 0) * 3
                 - GREATEST(0, COALESCE(s.avg_resolution_hours, 0) - 24) * 0.1
                 + (COALESCE(s.avg_csat, 4) - 4) * 5)             AS score_support,
  -- Commercial (0-30)
  CASE WHEN c.expansion_last_180d THEN 20 ELSE 0 END
    + CASE WHEN c.days_to_renewal BETWEEN 1 AND 90 THEN 0
           WHEN c.days_to_renewal BETWEEN 91 AND 180 THEN 5
           ELSE 10 END                                            AS score_commercial,
  -- Composite
  LEAST(100, ROUND(
       LEAST(45, ROUND(
            (COALESCE(u.active_users_90d, 0)::numeric / NULLIF(a.seats_purchased, 0)) * 20
          + LEAST(15, COALESCE(u.active_days_90d, 0) * 0.2)
          + LEAST(10, COALESCE(u.sbom_exports_90d, 0) * 0.5)
       ))
     + GREATEST(0, 25 - COALESCE(s.p1_p2_tickets, 0) * 3
                       - GREATEST(0, COALESCE(s.avg_resolution_hours, 0) - 24) * 0.1
                       + (COALESCE(s.avg_csat, 4) - 4) * 5)
     + CASE WHEN c.expansion_last_180d THEN 20 ELSE 0 END
       + CASE WHEN c.days_to_renewal BETWEEN 1 AND 90 THEN 0
              WHEN c.days_to_renewal BETWEEN 91 AND 180 THEN 5
              ELSE 10 END
  ))                                                              AS health_score
FROM commercial c
JOIN accounts a ON a.id = c.account_id
LEFT JOIN usage_90d u   ON u.account_id = c.account_id
LEFT JOIN support_90d s ON s.account_id = c.account_id
ORDER BY health_score ASC, c.arr DESC;
