-- =============================================================================
-- SHIPPING COST DEEP-DIVE ANALYSIS
-- Purpose: Isolate root causes of recent shipping cost increase by carrier,
--          service level, region, and weight band.
-- Source:  dosedaily-prod.fct_fulfillments.v_shipments
-- Author:  Data Engineering + Operations Analyst
-- Date:    2026-05-14
-- Guardrails:
--   - No raw PII in output (addresses excluded, state-level geo only)
--   - Voided shipments and return labels excluded
--   - Partition pruning via ship_date filter
-- =============================================================================

-- ---------------------------------------------------------------------------
-- SECTION 1: BASE SHIPMENT CTE (Filtered, Cleaned, Partition-Pruned)
-- ---------------------------------------------------------------------------

WITH base AS (
  SELECT
    shipmentid,
    orderid,
    ordernumber,
    ship_date,
    ship_datetime,
    order_date,
    carrier_code,
    carrier_code_clean,
    service_code,
    shipping_region,
    ship_to_state,
    shipment_cost,
    insurance_cost,
    total_shipping_cost,
    customer_shipping_amt_paid,
    weight_pounds,
    weight_value,
    weight_units,
    cost_per_pound,
    package_volume_cubic,
    is_voided,
    is_return_label,
    order_status
  FROM `dosedaily-prod.fct_fulfillments.v_shipments`
  WHERE ship_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 6 MONTH)
    AND (is_voided = FALSE OR is_voided IS NULL)
    AND (is_return_label = FALSE OR is_return_label IS NULL)
    AND order_status NOT IN ('cancelled')
    AND ship_date IS NOT NULL
),

-- ---------------------------------------------------------------------------
-- SECTION 2: WEIGHT BAND CLASSIFICATION
-- ---------------------------------------------------------------------------

classified AS (
  SELECT
    *,
    CASE
      WHEN weight_pounds IS NULL THEN 'Unknown'
      WHEN weight_pounds <= 0.5  THEN '0-0.5 lb'
      WHEN weight_pounds <= 1.0  THEN '0.5-1 lb'
      WHEN weight_pounds <= 2.0  THEN '1-2 lb'
      WHEN weight_pounds <= 3.0  THEN '2-3 lb'
      WHEN weight_pounds <= 5.0  THEN '3-5 lb'
      ELSE '5+ lb'
    END AS weight_band,
    DATE_TRUNC(ship_date, MONTH) AS ship_month,
    DATE_TRUNC(ship_date, WEEK(MONDAY)) AS ship_week
  FROM base
),

-- ---------------------------------------------------------------------------
-- SECTION 3: MONTHLY TREND (Overall)
-- ---------------------------------------------------------------------------

monthly_trend AS (
  SELECT
    ship_month,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(shipment_cost)                                  AS avg_carrier_cost,
    AVG(insurance_cost)                                 AS avg_insurance_cost,
    AVG(weight_pounds)                                  AS avg_weight_lbs,
    AVG(cost_per_pound)                                 AS avg_cost_per_lb,
    SUM(customer_shipping_amt_paid)                     AS total_customer_paid,
    SUM(total_shipping_cost) - SUM(customer_shipping_amt_paid) AS shipping_margin_gap
  FROM classified
  GROUP BY ship_month
),

-- ---------------------------------------------------------------------------
-- SECTION 4: WEEKLY TREND (Overall)
-- ---------------------------------------------------------------------------

weekly_trend AS (
  SELECT
    ship_week,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(weight_pounds)                                  AS avg_weight_lbs
  FROM classified
  GROUP BY ship_week
),

-- ---------------------------------------------------------------------------
-- SECTION 5: CARRIER BREAKDOWN (Month-over-Month)
-- ---------------------------------------------------------------------------

carrier_monthly AS (
  SELECT
    ship_month,
    carrier_code_clean,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(weight_pounds)                                  AS avg_weight_lbs,
    AVG(cost_per_pound)                                 AS avg_cost_per_lb,
    SUM(total_shipping_cost)
      / NULLIF(SUM(SUM(total_shipping_cost)) OVER (PARTITION BY ship_month), 0)
                                                        AS pct_of_monthly_cost
  FROM classified
  GROUP BY ship_month, carrier_code_clean
),

-- ---------------------------------------------------------------------------
-- SECTION 6: SERVICE CODE BREAKDOWN (within Carrier)
-- ---------------------------------------------------------------------------

service_monthly AS (
  SELECT
    ship_month,
    carrier_code_clean,
    service_code,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(weight_pounds)                                  AS avg_weight_lbs
  FROM classified
  GROUP BY ship_month, carrier_code_clean, service_code
),

-- ---------------------------------------------------------------------------
-- SECTION 7: REGION BREAKDOWN (Month-over-Month)
-- ---------------------------------------------------------------------------

region_monthly AS (
  SELECT
    ship_month,
    shipping_region,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(weight_pounds)                                  AS avg_weight_lbs,
    AVG(cost_per_pound)                                 AS avg_cost_per_lb
  FROM classified
  GROUP BY ship_month, shipping_region
),

-- ---------------------------------------------------------------------------
-- SECTION 8: WEIGHT BAND BREAKDOWN (Month-over-Month)
-- ---------------------------------------------------------------------------

weight_monthly AS (
  SELECT
    ship_month,
    weight_band,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(weight_pounds)                                  AS avg_weight_lbs
  FROM classified
  GROUP BY ship_month, weight_band
),

-- ---------------------------------------------------------------------------
-- SECTION 9: PERIOD-OVER-PERIOD COMPARISON (Recent 3 mo vs Prior 3 mo)
-- ---------------------------------------------------------------------------

period_flags AS (
  SELECT
    *,
    CASE
      WHEN ship_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 3 MONTH) THEN 'recent_3m'
      ELSE 'prior_3m'
    END AS period
  FROM classified
),

carrier_period_comparison AS (
  SELECT
    period,
    carrier_code_clean,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(weight_pounds)                                  AS avg_weight_lbs,
    AVG(cost_per_pound)                                 AS avg_cost_per_lb
  FROM period_flags
  GROUP BY period, carrier_code_clean
),

region_period_comparison AS (
  SELECT
    period,
    shipping_region,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment
  FROM period_flags
  GROUP BY period, shipping_region
),

weight_period_comparison AS (
  SELECT
    period,
    weight_band,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment
  FROM period_flags
  GROUP BY period, weight_band
),

-- ---------------------------------------------------------------------------
-- SECTION 10: TOP 10 COSTLIEST SERVICE CODES (Recent 3 Months)
-- ---------------------------------------------------------------------------

top_service_codes AS (
  SELECT
    carrier_code_clean,
    service_code,
    COUNT(DISTINCT shipmentid)                          AS shipment_count,
    SUM(total_shipping_cost)                            AS total_cost,
    AVG(total_shipping_cost)                            AS avg_cost_per_shipment,
    AVG(weight_pounds)                                  AS avg_weight_lbs
  FROM period_flags
  WHERE period = 'recent_3m'
  GROUP BY carrier_code_clean, service_code
  ORDER BY total_cost DESC
  LIMIT 10
)

-- =============================================================================
-- RESULT SETS: Run each SELECT individually or union as needed
-- =============================================================================

-- >> RESULT 1: Monthly Trend
-- SELECT * FROM monthly_trend ORDER BY ship_month;

-- >> RESULT 2: Weekly Trend
-- SELECT * FROM weekly_trend ORDER BY ship_week;

-- >> RESULT 3: Carrier × Month
-- SELECT * FROM carrier_monthly ORDER BY ship_month, total_cost DESC;

-- >> RESULT 4: Service Code × Carrier × Month
-- SELECT * FROM service_monthly ORDER BY ship_month, total_cost DESC;

-- >> RESULT 5: Region × Month
-- SELECT * FROM region_monthly ORDER BY ship_month, total_cost DESC;

-- >> RESULT 6: Weight Band × Month
-- SELECT * FROM weight_monthly ORDER BY ship_month, total_cost DESC;

-- >> RESULT 7: Carrier Period Comparison (Recent 3m vs Prior 3m)
-- SELECT * FROM carrier_period_comparison ORDER BY carrier_code_clean, period;

-- >> RESULT 8: Region Period Comparison
-- SELECT * FROM region_period_comparison ORDER BY shipping_region, period;

-- >> RESULT 9: Weight Band Period Comparison
-- SELECT * FROM weight_period_comparison ORDER BY weight_band, period;

-- >> RESULT 10: Top 10 Costliest Service Codes (Recent 3m)
-- SELECT * FROM top_service_codes;

-- =============================================================================
-- DEFAULT OUTPUT: Monthly Trend (uncomment others as needed)
-- =============================================================================
SELECT * FROM monthly_trend ORDER BY ship_month;
