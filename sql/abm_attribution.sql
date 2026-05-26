-- USED BY: automations/04-abm-orchestrator/attribution.py
-- Multi-touch attribution for ABM campaigns. Counts every touchpoint (email, ad click,
-- LinkedIn engagement, website visit) against the target-account list across the
-- 90 days before opportunity creation and applies a U-shaped weighting:
-- 40% first touch, 40% lead-creating touch, 20% distributed across the middle.

WITH abm_accounts AS (
  SELECT account_id, target_list_name, added_at
  FROM abm_target_lists
  WHERE active = TRUE
),
touches AS (
  -- Marketo email opens/clicks against ABM accounts
  SELECT
    a.account_id,
    a.target_list_name,
    ma.activity_date                       AS touch_at,
    CASE ma.activity_type
      WHEN 10 THEN 'email_open'
      WHEN 11 THEN 'email_click'
      WHEN 46 THEN 'website_visit'
      ELSE 'other'
    END                                    AS channel,
    1.0                                    AS touch_value
  FROM marketo_activities ma
  JOIN contacts c    ON c.email = ma.lead_email
  JOIN abm_accounts a ON a.account_id = c.account_id
  WHERE ma.activity_date >= CURRENT_DATE - INTERVAL '180 days'

  UNION ALL

  -- LinkedIn / display ad clicks
  SELECT
    a.account_id,
    a.target_list_name,
    ac.clicked_at                          AS touch_at,
    ac.platform                            AS channel,
    1.0                                    AS touch_value
  FROM ad_clicks ac
  JOIN contacts c    ON c.email = ac.contact_email
  JOIN abm_accounts a ON a.account_id = c.account_id
  WHERE ac.clicked_at >= CURRENT_DATE - INTERVAL '180 days'
),
opps_in_window AS (
  SELECT o.id AS opportunity_id, o.account_id, o.created_date, o.amount, o.is_won, o.is_closed
  FROM opportunities o
  WHERE o.created_date >= CURRENT_DATE - INTERVAL '180 days'
),
weighted_touches AS (
  SELECT
    t.account_id,
    t.target_list_name,
    t.channel,
    o.opportunity_id,
    o.amount,
    o.is_won,
    CASE
      WHEN ROW_NUMBER() OVER (PARTITION BY o.opportunity_id ORDER BY t.touch_at ASC) = 1 THEN 0.4
      WHEN ROW_NUMBER() OVER (PARTITION BY o.opportunity_id ORDER BY t.touch_at DESC) = 1 THEN 0.4
      ELSE 0.2 / NULLIF(COUNT(*) OVER (PARTITION BY o.opportunity_id) - 2, 0)
    END AS u_weight
  FROM touches t
  JOIN opps_in_window o
    ON o.account_id = t.account_id
   AND t.touch_at <= o.created_date
   AND t.touch_at >= o.created_date - INTERVAL '90 days'
)
SELECT
  target_list_name,
  channel,
  COUNT(DISTINCT opportunity_id)                        AS opps_influenced,
  ROUND(SUM(amount * u_weight))                         AS attributed_pipeline,
  ROUND(SUM(amount * u_weight * is_won::int))           AS attributed_revenue
FROM weighted_touches
GROUP BY 1, 2
ORDER BY attributed_pipeline DESC;
