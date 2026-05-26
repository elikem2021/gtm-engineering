-- USED BY: automations/05-forecasting-suite/renewal_risk_model.py
-- One row per account, with the feature set the sklearn model consumes to predict
-- churn risk at the next renewal. Engineered features: usage trend deltas (not raw counts),
-- support sentiment, champion engagement, expansion signal.

WITH usage_recent AS (
  SELECT account_id,
         SUM(events) FILTER (WHERE event_date >= CURRENT_DATE - INTERVAL '30 days')  AS events_30d,
         SUM(events) FILTER (WHERE event_date >= CURRENT_DATE - INTERVAL '60 days'
                                AND event_date <  CURRENT_DATE - INTERVAL '30 days') AS events_30d_prev,
         COUNT(DISTINCT user_id) FILTER (WHERE event_date >= CURRENT_DATE - INTERVAL '30 days') AS users_30d,
         COUNT(DISTINCT user_id) FILTER (WHERE event_date >= CURRENT_DATE - INTERVAL '60 days'
                                            AND event_date <  CURRENT_DATE - INTERVAL '30 days') AS users_30d_prev
  FROM product_usage_daily
  GROUP BY 1
),
support_recent AS (
  SELECT account_id,
         COUNT(*) FILTER (WHERE priority IN ('P1','P2')
                            AND created_at >= CURRENT_DATE - INTERVAL '90 days') AS p1_p2_90d,
         AVG(csat_score)         FILTER (WHERE csat_score IS NOT NULL
                                           AND created_at >= CURRENT_DATE - INTERVAL '90 days') AS csat_90d
  FROM zendesk_tickets
  GROUP BY 1
),
champion_signal AS (
  SELECT c.account_id,
         MAX(CASE WHEN c.role_change_at >= CURRENT_DATE - INTERVAL '180 days'
                  THEN 1 ELSE 0 END)                                AS champion_changed_180d,
         COUNT(DISTINCT c.id) FILTER (WHERE c.title ILIKE '%security%'
                                        OR c.title ILIKE '%appsec%'
                                        OR c.title ILIKE '%ospo%')   AS security_contacts_count
  FROM contacts c
  GROUP BY 1
)
SELECT
  a.id                                              AS account_id,
  a.arr,
  a.industry,
  a.account_segment,
  -- Adoption deltas (the real signal, not raw counts)
  ROUND(((COALESCE(u.events_30d, 0) - COALESCE(u.events_30d_prev, 0))
          ::numeric / NULLIF(u.events_30d_prev, 0)), 3)  AS events_growth_pct,
  ROUND(((COALESCE(u.users_30d, 0)  - COALESCE(u.users_30d_prev, 0))
          ::numeric / NULLIF(u.users_30d_prev, 0)), 3)   AS users_growth_pct,
  -- Support pressure
  COALESCE(s.p1_p2_90d, 0)                          AS p1_p2_tickets_90d,
  COALESCE(s.csat_90d, 4.0)                         AS csat_90d,
  -- Relationship
  COALESCE(ch.champion_changed_180d, 0)             AS champion_changed_180d,
  COALESCE(ch.security_contacts_count, 0)           AS security_contacts_count,
  -- Time to renewal
  DATE_PART('day', a.renewal_date - CURRENT_DATE)   AS days_to_renewal,
  -- Label (computed for training set only — null for inference rows)
  CASE
    WHEN a.renewal_date < CURRENT_DATE AND a.renewed = FALSE THEN 1
    WHEN a.renewal_date < CURRENT_DATE AND a.renewed = TRUE  THEN 0
    ELSE NULL
  END                                               AS churned_at_renewal
FROM accounts a
LEFT JOIN usage_recent    u  ON u.account_id  = a.id
LEFT JOIN support_recent  s  ON s.account_id  = a.id
LEFT JOIN champion_signal ch ON ch.account_id = a.id;
