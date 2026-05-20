-- =============================================================================
-- MODULE 1: Triple Whale First-Click Attribution by Channel — Monthly
-- Period: Jan 2025 – Apr 2026
-- Attribution Model: First Click
-- Grain: One row per channel × month
-- =============================================================================
-- CONFIRMED SOURCES (all schemas validated via INFORMATION_SCHEMA 2026-05-14):
--   Spend:       dosedaily-prod.fct_marketing.v_combined_spend
--                  → date (DATE), channel_clean (STRING), spend (FLOAT64)
--   Attribution: dosedaily-prod.fct_customer.v_customer_attribution
--                  → order_date (DATE), order_id (STRING), first_click_channel (STRING)
--   Orders:      dosedaily-prod.fct_orders.orders
--                  → order_id (INT64), customer_order_index (INT64), net_revenue
-- NOTE: v_customer_attribution has raw channel labels (truncated UTMs, sitelink
--       variants). A CASE mapping normalizes them to match v_combined_spend.channel_clean.
-- NOTE: Per-channel sessions not available. TW summary only has total pixel sessions.
-- =============================================================================

WITH
  channel_spend AS (
    SELECT
      DATE_TRUNC(date, MONTH)                                  AS report_month,
      channel_clean                                            AS channel,
      SUM(spend)                                               AS tw_spend
    FROM `dosedaily-prod.fct_marketing.v_combined_spend`
    WHERE date >= '2025-01-01'
      AND date <  '2026-05-01'
    GROUP BY 1, 2
  ),

  attribution_mapped AS (
    SELECT
      a.order_date,
      CAST(a.order_id AS INT64)                                AS order_id,
      CASE
        WHEN a.first_click_channel LIKE 'facebook%'              THEN 'meta'
        WHEN a.first_click_channel LIKE 'google%'
          OR a.first_click_channel IN ('g', 'goo', 'googl')      THEN 'google-ads'
        WHEN a.first_click_channel LIKE 'tiktok%'                THEN 'tiktok'
        WHEN a.first_click_channel LIKE 'snapchat%'              THEN 'snapchat'
        WHEN a.first_click_channel LIKE 'pinterest%'             THEN 'pinterest'
        WHEN a.first_click_channel LIKE 'twitter%'               THEN 'twitter'
        WHEN a.first_click_channel LIKE 'applovi%'
          OR a.first_click_channel IN ('appl', 'applov', 'app',
            'applovin')                                          THEN 'applovin'
        WHEN a.first_click_channel IN ('bing')                   THEN 'bing'
        WHEN a.first_click_channel IN ('taboola')                THEN 'taboola'
        WHEN a.first_click_channel IN ('outbrain')               THEN 'native-ads'
        WHEN a.first_click_channel IN ('reddit')                 THEN 'reddit'
        WHEN a.first_click_channel IN ('rokt')                   THEN 'rokt'
        WHEN a.first_click_channel IN ('liveintent')             THEN 'liveintent'
        WHEN a.first_click_channel IN ('awin')                   THEN 'awin'
        WHEN a.first_click_channel IN ('affiliate', 'friendbuy',
          'talkable')                                            THEN 'affiliate'
        WHEN a.first_click_channel LIKE '%podcast%'
          OR a.first_click_channel = 'po'                        THEN 'podcast'
        WHEN a.first_click_channel IN ('influencers', 'infl',
          'youtube-infl')                                        THEN 'influencer'
        WHEN a.first_click_channel IN ('newsletter', 'news',
          'klaviyo', 'email', 'omnisend', 'postscript',
          'postscript_psn', 'lob')                               THEN 'newsletter'
        WHEN a.first_click_channel IN ('youtube')                THEN 'youtube'
        WHEN a.first_click_channel IN ('ctv')                    THEN 'tv'
        ELSE 'other'
      END                                                      AS channel_clean
    FROM `dosedaily-prod.fct_customer.v_customer_attribution`    AS a
    WHERE a.order_date >= '2025-01-01'
      AND a.order_date <  '2026-05-01'
  ),

  tw_orders AS (
    SELECT
      DATE_TRUNC(am.order_date, MONTH)                         AS report_month,
      am.channel_clean                                         AS channel,
      COUNT(DISTINCT am.order_id)                              AS tw_conversions,
      COUNT(DISTINCT CASE
        WHEN o.customer_order_index = 1 THEN am.order_id
      END)                                                     AS tw_nc_conversions,
      SUM(CASE
        WHEN o.customer_order_index = 1 THEN o.net_revenue
        ELSE 0
      END)                                                     AS tw_nc_revenue
    FROM attribution_mapped                                      AS am
    LEFT JOIN `dosedaily-prod.fct_orders.orders`                 AS o
      ON am.order_id = o.order_id
    GROUP BY 1, 2
  )

SELECT
  sp.report_month,
  sp.channel,
  sp.tw_spend,
  COALESCE(o.tw_conversions, 0)                                AS tw_conversions,
  COALESCE(o.tw_nc_conversions, 0)                             AS tw_nc_conversions,
  SAFE_DIVIDE(sp.tw_spend,
    COALESCE(o.tw_nc_conversions, 0))                          AS tw_cac,
  COALESCE(o.tw_nc_revenue, 0) * 0.67                          AS tw_nc_contribution_margin,
  SAFE_DIVIDE(
    SAFE_DIVIDE(sp.tw_spend, COALESCE(o.tw_nc_conversions, 0)),
    SAFE_DIVIDE(COALESCE(o.tw_nc_revenue, 0) * 0.67,
      COALESCE(o.tw_nc_conversions, 0))
  )                                                            AS tw_cac_to_ltv_ratio
FROM channel_spend                                               AS sp
LEFT JOIN tw_orders                                              AS o
  ON  sp.report_month = o.report_month
  AND sp.channel      = o.channel
ORDER BY sp.report_month, sp.channel
;
