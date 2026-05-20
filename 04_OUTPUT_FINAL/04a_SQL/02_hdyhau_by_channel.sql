-- =============================================================================
-- MODULE 2: HDYHAU (How Did You Hear About Us) Survey by Channel — Monthly
-- Period: Jan 2025 – Apr 2026
-- Source: UNION of v_post_purchase_survey_fairing + v_post_purchase_survey_kno
-- Grain: One row per implied channel × month
-- =============================================================================
-- CONFIRMED SOURCES:
--   Fairing: dosedaily-prod.fct_surveys.v_post_purchase_survey_fairing
--            (submitted_at TIMESTAMP, shopify_customer_id STRING, how_did_you_hear_about_us STRING)
--   Kno:     dosedaily-prod.fct_surveys.v_post_purchase_survey_kno
--            (submitted_at TIMESTAMP, shopify_customer_id STRING, how_did_you_hear_about_us STRING)
--   Spend:   dosedaily-prod.fct_marketing.v_combined_spend (date DATE, channel_clean STRING, spend FLOAT64)
--   Orders:  dosedaily-prod.fct_orders.orders (customer_id, customer_order_index, net_revenue)
--
-- NOTE: HDYHAU responses are free-text. Top values are standardized
--       (facebook, instagram, tiktok, google, youtube, tv, friend or family member, etc.)
--       but long-tail responses need grouping. A CASE mapping is applied below.
-- NOTE: Survey tables have no order_id. Join path: shopify_customer_id → orders.customer_id.
--       Each survey response is matched to the customer's closest order by date.
-- NOTE: HDYHAU may capture repeat customers starting new subs — not just NC.
--       hdyhau_repeat_conversions column flags this explicitly.
-- =============================================================================

WITH
  survey_fairing AS (
    SELECT
      CAST(shopify_customer_id AS INT64)                       AS customer_id,
      submitted_at,
      how_did_you_hear_about_us                                AS hdyhau_raw,
      'fairing'                                                AS survey_source
    FROM `dosedaily-prod.fct_surveys.v_post_purchase_survey_fairing`
    WHERE submitted_at >= '2025-01-01'
      AND submitted_at <  '2026-05-01'
      AND how_did_you_hear_about_us IS NOT NULL
      AND TRIM(how_did_you_hear_about_us) != ''
  ),

  survey_kno AS (
    SELECT
      CAST(shopify_customer_id AS INT64)                       AS customer_id,
      submitted_at,
      how_did_you_hear_about_us                                AS hdyhau_raw,
      'kno'                                                    AS survey_source
    FROM `dosedaily-prod.fct_surveys.v_post_purchase_survey_kno`
    WHERE submitted_at >= '2025-01-01'
      AND submitted_at <  '2026-05-01'
      AND how_did_you_hear_about_us IS NOT NULL
      AND TRIM(how_did_you_hear_about_us) != ''
  ),

  survey_combined AS (
    SELECT * FROM survey_fairing
    UNION ALL
    SELECT * FROM survey_kno
  ),

  -- Map free-text responses to standardized channel names.
  survey_mapped AS (
    SELECT
      customer_id,
      submitted_at,
      hdyhau_raw,
      survey_source,
      CASE
        WHEN LOWER(hdyhau_raw) LIKE '%facebook%'                       THEN 'Facebook'
        WHEN LOWER(hdyhau_raw) LIKE '%instagram%'                      THEN 'Instagram'
        WHEN LOWER(hdyhau_raw) LIKE '%tiktok%'
          OR LOWER(hdyhau_raw) LIKE '%tik tok%'                        THEN 'TikTok'
        WHEN LOWER(hdyhau_raw) LIKE '%google%'                         THEN 'Google'
        WHEN LOWER(hdyhau_raw) LIKE '%youtube%'                        THEN 'YouTube'
        WHEN LOWER(hdyhau_raw) LIKE '%tv%'
          OR LOWER(hdyhau_raw) LIKE '%television%'
          OR LOWER(hdyhau_raw) LIKE '%commercial%'                     THEN 'TV'
        WHEN LOWER(hdyhau_raw) LIKE '%friend%'
          OR LOWER(hdyhau_raw) LIKE '%family%'
          OR LOWER(hdyhau_raw) LIKE '%word of mouth%'
          OR LOWER(hdyhau_raw) LIKE '%referral%'                       THEN 'Friend / Family'
        WHEN LOWER(hdyhau_raw) LIKE '%podcast%'                        THEN 'Podcast'
        WHEN LOWER(hdyhau_raw) LIKE '%influencer%'
          OR LOWER(hdyhau_raw) LIKE '%celebrity%'                      THEN 'Influencer'
        WHEN LOWER(hdyhau_raw) LIKE '%snapchat%'
          OR LOWER(hdyhau_raw) LIKE '%snap%'                           THEN 'Snapchat'
        WHEN LOWER(hdyhau_raw) LIKE '%pinterest%'                      THEN 'Pinterest'
        WHEN LOWER(hdyhau_raw) LIKE '%email%'
          OR LOWER(hdyhau_raw) LIKE '%newsletter%'                     THEN 'Email / Newsletter'
        WHEN LOWER(hdyhau_raw) LIKE '%twitter%'
          OR LOWER(hdyhau_raw) LIKE '%x.com%'                          THEN 'Twitter / X'
        WHEN LOWER(hdyhau_raw) LIKE '%store%'
          OR LOWER(hdyhau_raw) LIKE '%retail%'
          OR LOWER(hdyhau_raw) LIKE '%sprouts%'
          OR LOWER(hdyhau_raw) LIKE '%vitamin shoppe%'                 THEN 'Retail / In-Store'
        WHEN LOWER(hdyhau_raw) LIKE '%doctor%'
          OR LOWER(hdyhau_raw) LIKE '%physician%'
          OR LOWER(hdyhau_raw) LIKE '%health%provider%'                THEN 'Doctor / HCP'
        WHEN LOWER(hdyhau_raw) LIKE '%mobile%app%'
          OR LOWER(hdyhau_raw) LIKE '%game%'
          OR LOWER(hdyhau_raw) LIKE '%app%'                            THEN 'Mobile App / Game'
        WHEN LOWER(hdyhau_raw) = 'other'                               THEN 'Other'
        ELSE 'Other'
      END                                                      AS hdyhau_channel
    FROM survey_combined
  ),

  -- Join survey to nearest order for each customer.
  -- Use the order closest to (and on or before) the survey submission.
  survey_with_order AS (
    SELECT
      s.customer_id,
      s.submitted_at,
      s.hdyhau_channel,
      s.survey_source,
      o.order_id,
      o.customer_order_index,
      o.net_revenue,
      ROW_NUMBER() OVER (
        PARTITION BY s.customer_id, s.submitted_at
        ORDER BY ABS(DATE_DIFF(DATE(s.submitted_at), o.created_at, DAY))
      )                                                        AS rn
    FROM survey_mapped                                           AS s
    INNER JOIN `dosedaily-prod.fct_orders.orders`                AS o
      ON s.customer_id = o.customer_id
      AND o.created_at >= DATE_SUB(DATE(s.submitted_at), INTERVAL 30 DAY)
      AND o.created_at <= DATE(s.submitted_at)
  ),

  survey_matched AS (
    SELECT * FROM survey_with_order WHERE rn = 1
  ),

  hdyhau_monthly AS (
    SELECT
      DATE_TRUNC(DATE(submitted_at), MONTH)                    AS report_month,
      hdyhau_channel,
      COUNT(DISTINCT order_id)                                 AS hdyhau_conversions,
      COUNT(DISTINCT CASE
        WHEN customer_order_index = 1 THEN order_id
      END)                                                     AS hdyhau_nc_conversions,
      COUNT(DISTINCT CASE
        WHEN customer_order_index > 1 THEN order_id
      END)                                                     AS hdyhau_repeat_conversions,
      COUNT(DISTINCT customer_id)                              AS hdyhau_respondents,
      SUM(CASE
        WHEN customer_order_index = 1 THEN net_revenue
        ELSE 0
      END)                                                     AS hdyhau_nc_revenue
    FROM survey_matched
    GROUP BY 1, 2
  ),

  -- Total spend per month for proportional allocation.
  monthly_spend AS (
    SELECT
      DATE_TRUNC(date, MONTH)                                  AS report_month,
      SUM(spend)                                               AS total_spend
    FROM `dosedaily-prod.fct_marketing.v_combined_spend`
    WHERE date >= '2025-01-01'
      AND date <  '2026-05-01'
    GROUP BY 1
  )

SELECT
  h.report_month,
  h.hdyhau_channel,
  ROUND(ms.total_spend * SAFE_DIVIDE(h.hdyhau_respondents,
    SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
  ), 2)                                                        AS hdyhau_implied_spend,
  h.hdyhau_conversions,
  h.hdyhau_nc_conversions,
  h.hdyhau_repeat_conversions,
  h.hdyhau_respondents,
  SAFE_DIVIDE(
    ROUND(ms.total_spend * SAFE_DIVIDE(h.hdyhau_respondents,
      SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
    ), 2),
    h.hdyhau_nc_conversions
  )                                                            AS hdyhau_cac,
  h.hdyhau_nc_revenue * 0.67                                   AS hdyhau_nc_contribution_margin,
  SAFE_DIVIDE(
    SAFE_DIVIDE(
      ROUND(ms.total_spend * SAFE_DIVIDE(h.hdyhau_respondents,
        SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
      ), 2),
      h.hdyhau_nc_conversions
    ),
    SAFE_DIVIDE(h.hdyhau_nc_revenue * 0.67, h.hdyhau_nc_conversions)
  )                                                            AS hdyhau_cac_to_ltv_ratio
FROM hdyhau_monthly                                              AS h
LEFT JOIN monthly_spend                                          AS ms
  ON h.report_month = ms.report_month
ORDER BY h.report_month, h.hdyhau_channel
;
