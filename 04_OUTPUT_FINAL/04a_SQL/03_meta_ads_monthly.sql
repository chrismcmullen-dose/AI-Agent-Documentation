-- =============================================================================
-- MODULE 3: Meta Ads Performance Metrics — Monthly
-- Period: Jan 2025 – Apr 2026
-- Source: dosedaily-raw.meta_ads.meta_ads_historical
-- Grain: One row per month
-- =============================================================================
-- Column names confirmed from INFORMATION_SCHEMA export (2026-05-14).
-- Backtick-quoted columns contain spaces per source schema.
-- =============================================================================

SELECT
  DATE_TRUNC(`Date`, MONTH)                                AS report_month,
  SUM(`Ad Spend`)                                          AS spend,
  SAFE_DIVIDE(SUM(`Ad Spend`), SUM(`Impressions`)) * 1000  AS cpm,
  SUM(`Impressions`)                                       AS impressions,
  SUM(`Outbound Clicks`)                                   AS fb_link_clicks,
  SAFE_DIVIDE(SUM(`Outbound Clicks`), SUM(`Impressions`))  AS ctr,
  SAFE_DIVIDE(SUM(`Ad Spend`), SUM(`Outbound Clicks`))     AS cpc,
  SAFE_DIVIDE(SUM(`Pixel New Customer Purchases`),
    SUM(`Pixel Sessions`))                                 AS nc_cvr,
  SAFE_DIVIDE(SUM(`Ad Spend`),
    SUM(`Pixel New Customer Purchases`))                   AS nc_cpa
FROM `dosedaily-raw.meta_ads.meta_ads_historical`
WHERE `Date` >= '2025-01-01'
  AND `Date` <  '2026-05-01'
GROUP BY 1
ORDER BY 1
;
