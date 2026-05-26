-- USED BY: automations/02-event-automation/post_event.py
-- Track every event-sourced lead through to its current opportunity outcome.
-- Answers the question marketing actually cares about: "did the event drive revenue?"

WITH event_leads AS (
  SELECT
    hc.id              AS contact_id,
    hc.email,
    hc.first_event_attended,
    hc.first_event_date,
    hc.account_id
  FROM hubspot_contacts hc
  WHERE hc.first_event_attended IS NOT NULL
    AND hc.first_event_date >= CURRENT_DATE - INTERVAL '365 days'
),
opps AS (
  SELECT
    o.id          AS opportunity_id,
    o.account_id,
    o.created_date,
    o.amount,
    o.stage_name,
    o.is_closed,
    o.is_won,
    o.close_date
  FROM opportunities o
)
SELECT
  el.first_event_attended                                                          AS event,
  COUNT(DISTINCT el.contact_id)                                                    AS leads_captured,
  COUNT(DISTINCT o.opportunity_id) FILTER (
    WHERE o.created_date BETWEEN el.first_event_date AND el.first_event_date + INTERVAL '120 days'
  )                                                                                AS opps_created_within_120d,
  COUNT(DISTINCT o.opportunity_id) FILTER (WHERE o.is_won)                         AS opps_closed_won,
  ROUND(SUM(o.amount) FILTER (WHERE o.is_won))                                     AS revenue_won,
  ROUND(
    100.0 * COUNT(DISTINCT o.opportunity_id) FILTER (WHERE o.is_won)::numeric
         / NULLIF(COUNT(DISTINCT el.contact_id), 0),
    2
  )                                                                                AS lead_to_win_rate_pct
FROM event_leads el
LEFT JOIN opps o ON o.account_id = el.account_id
GROUP BY 1
ORDER BY revenue_won DESC NULLS LAST;
