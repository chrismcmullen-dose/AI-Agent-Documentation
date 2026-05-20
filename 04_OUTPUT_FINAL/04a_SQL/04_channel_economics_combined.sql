-- =============================================================================
-- MODULE 4: Channel Economics Combined — Monthly Master Query
-- Period: Jan 2025 – Apr 2026 (16 months)
-- Joins: TW First-Click + HDYHAU Survey + Meta Ads + Margin Payback
-- Grain: One output per section (TW × month, HDYHAU × month, Meta × month)
-- =============================================================================
-- SOURCES:
--   Spend:       dosedaily-prod.fct_marketing.combined_spend
--   Sessions:    dosedaily-prod.fct_marketing.v_triple_whale_summary_metrics
--   Attribution: dosedaily-prod.fct_customer.v_customer_attribution (first-click)
--   HDYHAU:      dosedaily-prod.fct_surveys.v_post_purchase_survey_fairing
--                dosedaily-prod.fct_surveys.v_post_purchase_survey_kno
--   Meta Ads:    dosedaily-raw.meta_ads.meta_ads_historical
--   Validation:  dosedaily-prod.fct_reporting.v_daily_kpis_cac_summary
-- =============================================================================
-- DRY-RUN ESTIMATE:
--   v_customer_attribution:          ~500K rows × 16 mo → est. <500 MB
--   meta_ads_historical:             ~800K (campaign-day) → est. <200 MB
--   fct_surveys (Fairing + Kno):     ~320K → est. <100 MB
--   combined_spend:                  ~16K (channel-day) → est. <10 MB
--   v_triple_whale_summary_metrics:  ~16K → est. <10 MB
--   TOTAL ESTIMATED SCAN:            <1 GB
--   PARTITION PRUNING:               date filters in every CTE
-- =============================================================================
-- VERIFY CHECKLIST (run before execution):
--   1. SELECT column_name FROM `dosedaily-prod.fct_marketing.INFORMATION_SCHEMA.COLUMNS`
--      WHERE table_name = 'combined_spend';
--   2. SELECT column_name FROM `dosedaily-prod.fct_marketing.INFORMATION_SCHEMA.COLUMNS`
--      WHERE table_name = 'v_triple_whale_summary_metrics';
--   3. SELECT column_name FROM `dosedaily-prod.fct_surveys.INFORMATION_SCHEMA.COLUMNS`
--      WHERE table_name = 'v_post_purchase_survey_fairing';
--   4. SELECT column_name FROM `dosedaily-raw.meta_ads.INFORMATION_SCHEMA.COLUMNS`
--      WHERE table_name = 'meta_ads_historical';
--   5. SELECT DISTINCT first_click_channel FROM `dosedaily-prod.fct_customer.v_customer_attribution`
--      WHERE LOWER(first_click_channel) LIKE '%meta%' OR LOWER(first_click_channel) LIKE '%facebook%';
-- =============================================================================

-- ─────────────────────────────────────────────────────────────────────────────
-- SHARED CTEs: Spend + Sessions (used by Sections A and B)
-- ─────────────────────────────────────────────────────────────────────────────
WITH
  channel_spend AS (
    SELECT
      DATE_TRUNC(date, MONTH)                                  AS report_month,  -- VERIFY: date column
      channel,                                                                   -- VERIFY: may be `channel_name`, `source`, `platform`
      SUM(spend)                                               AS spend
    FROM `dosedaily-prod.fct_marketing.combined_spend`                           -- VERIFY: exact casing
    WHERE date >= '2025-01-01'
      AND date <  '2026-05-01'
    GROUP BY 1, 2
  ),

  channel_sessions AS (
    SELECT
      DATE_TRUNC(date, MONTH)                                  AS report_month,  -- VERIFY: date column
      channel,                                                                   -- VERIFY: column name
      SUM(sessions)                                            AS sessions       -- VERIFY: sessions column
    FROM `dosedaily-prod.fct_marketing.v_triple_whale_summary_metrics`
    WHERE date >= '2025-01-01'
      AND date <  '2026-05-01'
    GROUP BY 1, 2
  ),

-- ─────────────────────────────────────────────────────────────────────────────
-- SECTION A: TW First-Click Attribution by Channel
-- ─────────────────────────────────────────────────────────────────────────────
  tw_orders AS (
    SELECT
      DATE_TRUNC(a.order_date, MONTH)                          AS report_month,
      a.first_click_channel                                    AS channel,
      COUNT(DISTINCT a.order_id)                               AS tw_conversions,
      COUNT(DISTINCT CASE
        WHEN a.customer_order_index = 1 THEN a.order_id
      END)                                                     AS tw_nc_conversions,
      SUM(CASE
        WHEN a.customer_order_index = 1 THEN a.net_revenue     -- VERIFY: net_revenue column
        ELSE 0
      END)                                                     AS tw_nc_revenue
    FROM `dosedaily-prod.fct_customer.v_customer_attribution`    AS a
    WHERE a.order_date >= '2025-01-01'
      AND a.order_date <  '2026-05-01'
    GROUP BY 1, 2
  ),

  section_a AS (
    SELECT
      sp.report_month,
      sp.channel,
      sp.spend                                                 AS tw_spend,
      COALESCE(ss.sessions, 0)                                 AS tw_sessions,
      COALESCE(o.tw_conversions, 0)                            AS tw_conversions,
      COALESCE(o.tw_nc_conversions, 0)                         AS tw_nc_conversions,
      SAFE_DIVIDE(sp.spend,
        COALESCE(o.tw_nc_conversions, 0))                      AS tw_cac,
      COALESCE(o.tw_nc_revenue, 0) * 0.67                      AS tw_nc_contribution_margin,
      SAFE_DIVIDE(
        SAFE_DIVIDE(sp.spend, COALESCE(o.tw_nc_conversions, 0)),
        SAFE_DIVIDE(COALESCE(o.tw_nc_revenue, 0) * 0.67,
          COALESCE(o.tw_nc_conversions, 0))
      )                                                        AS tw_cac_to_ltv_ratio
    FROM channel_spend                                           AS sp
    LEFT JOIN channel_sessions                                   AS ss
      ON  sp.report_month = ss.report_month
      AND sp.channel      = ss.channel
    LEFT JOIN tw_orders                                          AS o
      ON  sp.report_month = o.report_month
      AND sp.channel      = o.channel
  ),

-- ─────────────────────────────────────────────────────────────────────────────
-- SECTION B: HDYHAU Survey-Implied Attribution by Channel
-- Source: UNION of v_post_purchase_survey_fairing + v_post_purchase_survey_kno
-- ─────────────────────────────────────────────────────────────────────────────
  survey_fairing AS (
    SELECT
      order_id,
      created_at               AS response_date,                -- VERIFY: date column
      response                 AS hdyhau_channel,               -- VERIFY: response column
      customer_id
    FROM `dosedaily-prod.fct_surveys.v_post_purchase_survey_fairing`
    WHERE created_at >= '2025-01-01'
      AND created_at <  '2026-05-01'
      AND LOWER(question) LIKE '%how did you hear%'             -- VERIFY: HDYHAU question filter
  ),

  survey_kno AS (
    SELECT
      order_id,
      created_at               AS response_date,
      response                 AS hdyhau_channel,
      customer_id
    FROM `dosedaily-prod.fct_surveys.v_post_purchase_survey_kno`
    WHERE created_at >= '2025-01-01'
      AND created_at <  '2026-05-01'
      AND LOWER(question) LIKE '%how did you hear%'
  ),

  survey_combined AS (
    SELECT * FROM survey_fairing
    UNION ALL
    SELECT * FROM survey_kno
  ),

  hdyhau_orders AS (
    SELECT
      DATE_TRUNC(s.response_date, MONTH)                       AS report_month,
      s.hdyhau_channel,
      COUNT(DISTINCT s.order_id)                               AS hdyhau_conversions,
      COUNT(DISTINCT CASE
        WHEN o.customer_order_index = 1 THEN s.order_id
      END)                                                     AS hdyhau_nc_conversions,
      COUNT(DISTINCT CASE
        WHEN o.customer_order_index > 1 THEN s.order_id
      END)                                                     AS hdyhau_repeat_conversions,
      COUNT(DISTINCT s.customer_id)                            AS hdyhau_respondents,
      SUM(CASE
        WHEN o.customer_order_index = 1 THEN o.net_revenue     -- VERIFY: net_revenue
        ELSE 0
      END)                                                     AS hdyhau_nc_revenue
    FROM survey_combined                                         AS s
    LEFT JOIN `dosedaily-prod.fct_orders.orders`                 AS o
      ON CAST(s.order_id AS INT64) = o.order_id
    GROUP BY 1, 2
  ),

  monthly_totals AS (
    SELECT
      sp.report_month,
      SUM(sp.spend)                                            AS total_spend,
      COALESCE(SUM(ss.sessions), 0)                            AS total_sessions
    FROM channel_spend                                           AS sp
    LEFT JOIN channel_sessions                                   AS ss
      ON  sp.report_month = ss.report_month
      AND sp.channel      = ss.channel
    GROUP BY 1
  ),

  section_b AS (
    SELECT
      h.report_month,
      h.hdyhau_channel,
      ROUND(t.total_spend * SAFE_DIVIDE(h.hdyhau_respondents,
        SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
      ), 2)                                                    AS hdyhau_implied_spend,
      ROUND(t.total_sessions * SAFE_DIVIDE(h.hdyhau_respondents,
        SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
      ), 0)                                                    AS hdyhau_implied_sessions,
      h.hdyhau_conversions,
      h.hdyhau_nc_conversions,
      h.hdyhau_repeat_conversions,
      SAFE_DIVIDE(
        ROUND(t.total_spend * SAFE_DIVIDE(h.hdyhau_respondents,
          SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
        ), 2),
        h.hdyhau_nc_conversions
      )                                                        AS hdyhau_cac,
      SAFE_DIVIDE(h.hdyhau_nc_conversions,
        ROUND(t.total_sessions * SAFE_DIVIDE(h.hdyhau_respondents,
          SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
        ), 0)
      )                                                        AS hdyhau_nc_cvr,
      SAFE_DIVIDE(h.hdyhau_conversions,
        ROUND(t.total_sessions * SAFE_DIVIDE(h.hdyhau_respondents,
          SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
        ), 0)
      )                                                        AS hdyhau_total_cvr,
      h.hdyhau_nc_revenue * 0.67                               AS hdyhau_nc_contribution_margin,
      SAFE_DIVIDE(
        SAFE_DIVIDE(
          ROUND(t.total_spend * SAFE_DIVIDE(h.hdyhau_respondents,
            SUM(h.hdyhau_respondents) OVER (PARTITION BY h.report_month)
          ), 2),
          h.hdyhau_nc_conversions
        ),
        SAFE_DIVIDE(h.hdyhau_nc_revenue * 0.67, h.hdyhau_nc_conversions)
      )                                                        AS hdyhau_cac_to_ltv_ratio
    FROM hdyhau_orders                                           AS h
    LEFT JOIN monthly_totals                                     AS t
      ON h.report_month = t.report_month
  ),

-- ─────────────────────────────────────────────────────────────────────────────
-- SECTION C: Meta Ads Platform Metrics
-- Source: dosedaily-raw.meta_ads.meta_ads_historical (all Meta metrics + Pixel Sessions)
-- Column names confirmed from INFORMATION_SCHEMA (2026-05-14)
-- ─────────────────────────────────────────────────────────────────────────────
  meta_platform AS (
    SELECT
      DATE_TRUNC(`Date`, MONTH)                                AS report_month,
      SUM(`Ad Spend`)                                          AS meta_spend,
      SUM(`Impressions`)                                       AS meta_impressions,
      SUM(`Outbound Clicks`)                                   AS meta_link_clicks,
      SUM(`Pixel Sessions`)                                    AS meta_sessions,
      SUM(`Pixel New Customer Purchases`)                      AS meta_pixel_nc_purchases,
      SUM(`Pixel Purchases`)                                   AS meta_pixel_purchases,
      SAFE_DIVIDE(SUM(`Ad Spend`), SUM(`Impressions`)) * 1000  AS meta_cpm,
      SAFE_DIVIDE(SUM(`Outbound Clicks`), SUM(`Impressions`))  AS meta_ctr,
      SAFE_DIVIDE(SUM(`Ad Spend`), SUM(`Outbound Clicks`))     AS meta_cpc
    FROM `dosedaily-raw.meta_ads.meta_ads_historical`
    WHERE `Date` >= '2025-01-01'
      AND `Date` <  '2026-05-01'
    GROUP BY 1
  ),

  meta_attribution AS (
    SELECT
      DATE_TRUNC(a.order_date, MONTH)                          AS report_month,
      COUNT(DISTINCT CASE
        WHEN a.customer_order_index = 1 THEN a.order_id
      END)                                                     AS meta_nc_orders,
      COUNT(DISTINCT a.order_id)                               AS meta_total_orders,
      SUM(CASE
        WHEN a.customer_order_index = 1 THEN a.net_revenue     -- VERIFY: net_revenue column
        ELSE 0
      END)                                                     AS meta_nc_revenue
    FROM `dosedaily-prod.fct_customer.v_customer_attribution`    AS a
    WHERE LOWER(a.first_click_channel) IN ('meta', 'facebook', 'meta ads')  -- VERIFY: label
      AND a.order_date >= '2025-01-01'
      AND a.order_date <  '2026-05-01'
    GROUP BY 1
  ),

  section_c AS (
    SELECT
      p.report_month,
      p.meta_spend,
      p.meta_cpm,
      p.meta_impressions,
      p.meta_link_clicks,
      p.meta_ctr,
      p.meta_cpc,
      SAFE_DIVIDE(a.meta_nc_orders, p.meta_sessions)           AS meta_nc_cvr,
      SAFE_DIVIDE(a.meta_total_orders, p.meta_sessions)        AS meta_total_cvr,
      SAFE_DIVIDE(p.meta_spend, a.meta_nc_orders)              AS meta_nc_cpa,
      p.meta_sessions                                          AS meta_pixel_sessions,
      p.meta_pixel_nc_purchases,
      p.meta_pixel_purchases,
      a.meta_nc_revenue * 0.67                                 AS meta_nc_contribution_margin,
      SAFE_DIVIDE(
        SAFE_DIVIDE(p.meta_spend, a.meta_nc_orders),
        SAFE_DIVIDE(a.meta_nc_revenue * 0.67, a.meta_nc_orders)
      )                                                        AS meta_cac_to_ltv_ratio
    FROM meta_platform                                           AS p
    LEFT JOIN meta_attribution                                   AS a
      ON p.report_month = a.report_month
  )

-- =============================================================================
-- FINAL OUTPUT: Run each SELECT separately for spreadsheet tabs.
-- =============================================================================

-- TAB 1: TW by Channel
SELECT 'TW_FIRST_CLICK' AS section, * FROM section_a ORDER BY report_month, channel;

-- TAB 2: HDYHAU by Channel (uncomment to run)
-- SELECT 'HDYHAU' AS section, * FROM section_b ORDER BY report_month, hdyhau_channel;

-- TAB 3: Meta (uncomment to run)
-- SELECT 'META' AS section, * FROM section_c ORDER BY report_month;
