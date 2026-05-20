-- ============================================================================
-- Cohort Retention: 24pk Swap vs. Non-Swap Subscription Baseline
-- Calendar-month activity rates, Dec 2024 – Apr 2025
-- Generated: 2026-05-19
-- ============================================================================
-- Swap: 5,335 customers (full cohort denominator, anyone on the email list)
-- Baseline: 159,396 subscription-start, non-swap customers active in window
-- Fulfillment-gated via fulfillments_v2 (status = 'SUCCESS')
-- ============================================================================

WITH

swap_hashes AS (
  SELECT DISTINCT
    TO_HEX(SHA256(LOWER(TRIM(raw_email)))) AS email_hash
  FROM `dosedaily-prod.staging.cohort_24pk_swap_emails`
),

fulfilled_order_ids AS (
  SELECT DISTINCT
    CAST(REGEXP_EXTRACT(f.order_id, r'(\d+)$') AS INT64) AS order_id_int
  FROM `dosedaily-raw.hevo_dataset_dosedaily_raw_LVdb.fulfillments_v2` f
  JOIN `dosedaily-raw.hevo_dataset_dosedaily_raw_LVdb.fulfillment_line_item_v2` fl
    ON f.id = fl.fulfillment_id
  WHERE f.status = 'SUCCESS'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY f.id ORDER BY f.__hevo__ingested_at DESC) = 1
),

orders_window AS (
  SELECT DISTINCT
    customer_id,
    DATE_TRUNC(date, MONTH) AS order_month
  FROM `dosedaily-prod.fct_orders.orders`
  WHERE customer_id IS NOT NULL
    AND date >= '2024-12-01'
    AND date < '2025-05-01'
    AND order_id IN (SELECT order_id_int FROM fulfilled_order_ids)
),

swap_customers AS (
  SELECT DISTINCT c.customer_id
  FROM `dosedaily-prod.dim_customers.customers` c
  INNER JOIN swap_hashes sh
    ON TO_HEX(SHA256(LOWER(TRIM(c.email)))) = sh.email_hash
),

active_base_customers AS (
  SELECT DISTINCT ow.customer_id
  FROM orders_window ow
  INNER JOIN `dosedaily-prod.fct_orders.orders` o
    ON ow.customer_id = o.customer_id
    AND o.customer_order_index = 1
  INNER JOIN `dosedaily-prod.fct_orders.order_line_items` li
    ON o.order_id = li.order_id
    AND li.has_subscription_tag = TRUE
  LEFT JOIN swap_customers sc
    ON ow.customer_id = sc.customer_id
  WHERE sc.customer_id IS NULL
),

swap_activity AS (
  SELECT
    ow.order_month,
    COUNT(DISTINCT ow.customer_id) AS active_customers
  FROM orders_window ow
  INNER JOIN swap_customers sc ON ow.customer_id = sc.customer_id
  GROUP BY 1
),

base_activity AS (
  SELECT
    ow.order_month,
    COUNT(DISTINCT ow.customer_id) AS active_customers
  FROM orders_window ow
  INNER JOIN active_base_customers abc ON ow.customer_id = abc.customer_id
  GROUP BY 1
),

swap_size AS (
  SELECT COUNT(DISTINCT customer_id) AS n FROM swap_customers
),

base_size AS (
  SELECT COUNT(DISTINCT customer_id) AS n FROM active_base_customers
)

SELECT
  'swap' AS segment,
  sa.order_month,
  ss.n AS cohort_size,
  sa.active_customers,
  ROUND(sa.active_customers * 100.0 / ss.n, 1) AS retention_pct
FROM swap_activity sa
CROSS JOIN swap_size ss

UNION ALL

SELECT
  'baseline' AS segment,
  ba.order_month,
  bs.n AS cohort_size,
  ba.active_customers,
  ROUND(ba.active_customers * 100.0 / bs.n, 1) AS retention_pct
FROM base_activity ba
CROSS JOIN base_size bs

ORDER BY segment, order_month
;
