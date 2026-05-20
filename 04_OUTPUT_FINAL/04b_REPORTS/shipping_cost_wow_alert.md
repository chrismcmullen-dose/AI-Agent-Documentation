# Shipping Cost Alert: Week-over-Week Spike + Trend Context

**Date:** 2026-05-14
**Prepared for:** Principal Data Engineer & Operations Team
**Source:** `dosedaily-prod.fct_fulfillments.v_shipments`
**PII Status:** Clean — state-level geo only, no raw addresses or customer identifiers

---

## BLUF

**Average shipping cost per shipment jumped $0.20 (+2.5%) in a single week — from $8.03 (wk of Apr 27) to $8.23 (wk of May 4).** This is not an isolated blip. It sits on top of a 6-month upward trend that has pushed the blended rate from $7.92 (Dec 2025) to $8.15 (May MTD), a $0.23 (+2.9%) structural increase. The May 4 week accelerated that trend due to a simultaneous AMZ Shipping rate tick and a UPS volume/rate surge concentrated in South Central and West zones.

**Estimated annualized impact if the May rate holds: ~$320K in incremental shipping cost** against the December baseline.

---

## 1. The 6-Month Trend (High Level)

| Month | Shipments | Avg Cost/Ship | Avg Weight (lb) | Cost/lb |
|-------|----------:|-------------:|-----------:|-------:|
| Nov 2025 | 123,108 | $7.99 | 8.27 | $1.04 |
| Dec 2025 | 231,951 | $7.92 | 8.25 | $1.03 |
| Jan 2026 | 219,965 | $7.97 | 8.21 | $1.05 |
| Feb 2026 | 191,989 | $7.98 | 8.21 | $1.05 |
| **Mar 2026** | **212,126** | **$8.05** | **8.23** | **$1.06** |
| **Apr 2026** | **218,469** | **$8.00** | **7.81** | **$1.44** |
| **May 2026*** | **95,832** | **$8.15** | **8.08** | **$1.12** |

*May is month-to-date.

- March was the inflection point — first month above $8.00.
- April's cost/lb spiked to $1.44 on a weight drop (7.81 lb), suggesting lighter packages entering the mix.
- May MTD is running at $8.15, the highest rate in the 6-month window.
- Insurance cost is $0.00 across all months — not a factor.
- Customer-paid shipping covers less than 1% of actual cost.

### Carrier Trend (Period Comparison: Recent 3m vs Prior 3m)

| Carrier | Prior 3m Avg | Recent 3m Avg | Delta | Volume Share |
|---------|------------:|-------------:|------:|------------:|
| **AMZ Shipping** | $7.11 | **$7.25** | **+$0.14 (+2.0%)** | **91%** |
| UPS | $15.33 | $15.39 | +$0.06 (+0.4%) | 7% |
| USPS | $21.71 | $20.24 | -$1.47 (-6.8%) | 2% |

Amazon Shipping handles 91% of volume. The $0.14/shipment increase translates to **~$80K incremental cost per quarter.**

### Region Trend (Period Comparison)

| Region | Prior 3m Avg | Recent 3m Avg | Delta |
|--------|------------:|-------------:|------:|
| Mountain | $9.07 | $9.35 | **+$0.28 (+3.1%)** |
| South Central | $8.16 | $8.34 | **+$0.18 (+2.2%)** |
| Southeast | $7.10 | $7.23 | +$0.13 (+1.8%) |
| Midwest | $8.23 | $8.33 | +$0.10 (+1.2%) |
| Northeast | $8.16 | $8.21 | +$0.05 (+0.6%) |
| West | $8.08 | $8.01 | -$0.07 (-0.9%) |

---

## 2. The Week-over-Week Spike: Apr 27 → May 4

| Metric | Wk of Apr 27 | Wk of May 4 | Delta |
|--------|------------:|------------:|------:|
| **Blended Avg Cost/Ship** | **$8.03** | **$8.23** | **+$0.20 (+2.5%)** |
| Shipment Count | 54,090 | 47,793 | -11.6% |
| Avg Weight | 7.87 lb | 8.06 lb | +0.19 lb |
| Total Cost | $434,338 | $393,319 | -9.4% |

### 2a. Carrier Decomposition

| Carrier | Wk Apr 27 Rate | Wk May 4 Rate | Rate Delta | Volume | Vol Change | Mix Share |
|---------|---------------:|-------------:|----------:|-------:|-----------:|----------:|
| **AMZ Shipping** | $7.23 | **$7.33** | **+$0.10** | 43,564 | +19.0% | **91.2%** |
| **UPS** | $15.41 | **$16.49** | **+$1.08** | 3,278 | +22.6% | **6.9%** |
| USPS | $21.79 | $20.97 | -$0.82 | 951 | +19.2% | 2.0% |

**Two simultaneous hits drove the $0.20 blended increase:**

1. **AMZ Shipping rate tick (+$0.10)** on 91% of volume = ~$0.09 of the $0.20 blended move.
2. **UPS rate surge (+$1.08) AND volume share expansion** (4.9% → 6.9%). At 2.3x the AMZ rate, every point of mix shift toward UPS amplifies the blended average = ~$0.11 of the $0.20 move.

### 2b. UPS Service Code Detail

| Service | Wk Apr 27 | Wk May 4 | Rate Delta | Vol Change |
|---------|----------:|----------:|----------:|-----------:|
| `ups_ground` | $13.80 (2,333 ships) | **$14.24** (2,798 ships) | **+$0.44** | **+20%** |
| `ups_2nd_day_air` | $26.44 (341 ships) | **$28.54** (475 ships) | **+$2.10** | **+39%** |
| `ups_next_day_air` | — | $135.37 (5 ships) | — | New volume |

**UPS 2nd Day Air is the sharpest signal:** +39% volume and +$2.10/shipment in a single week. This points to either a routing rule change, an SLA-driven batch of expedited orders, or a carrier allocation shift around May 1.

### 2c. Region Heat Map

| Region | Wk Apr 27 | Wk May 4 | Delta | Volume |
|--------|----------:|----------:|------:|-------:|
| **South Central** | $8.24 | **$8.61** | **+$0.37 (+4.5%)** | 6,243 |
| **West** | $8.11 | **$8.37** | **+$0.26 (+3.2%)** | 9,792 |
| Mountain | $9.40 | $9.78 | +$0.38 (+4.0%) | 2,421 |
| Northeast | $8.20 | $8.35 | +$0.15 (+1.8%) | 9,242 |
| Midwest | $8.44 | $8.44 | Flat | 8,366 |
| Southeast | $7.21 | $7.29 | +$0.08 (+1.1%) | 11,691 |

**South Central posted the steepest single-week regional move in the dataset** (+$0.37). Combined with West (+$0.26), these two zones drove the geographic component of the spike.

---

## 3. Root Cause Summary

| # | Driver | WoW Impact | Trend Impact | Action |
|---|--------|-----------|-------------|--------|
| 1 | **AMZ Shipping rate tick** | +$0.10/ship on 91% vol → ~$0.09 blended | +$0.25/ship over 5 months (+3.5%) | Engage Amazon Shipping rep on rate card. Benchmark against UPS/USPS same-zone ground. |
| 2 | **UPS volume + rate surge** | +$1.08 rate, +22.6% vol → ~$0.11 blended | UPS mix holding at ~7% of volume | Audit why UPS share spiked wk of May 4. Check if carrier routing rules or fulfillment allocation changed ~May 1. |
| 3 | **UPS 2nd Day Air spike** | +$2.10/ship, +39% vol in one week | $141K total in recent 3 months at $26.10 avg | Review which orders require 2-day. Shift eligible orders to ground (~$70K/quarter savings if 50% eligible). |
| 4 | **South Central + West zone pressure** | +$0.37 and +$0.26 in one week | Mountain (+3.1%) and South Central (+2.2%) leading trend | Evaluate secondary fulfillment center or zone-optimized carrier routing. |
| 5 | **Lightweight SKU unbundling** | Not a factor this week | Sub-1lb shipments grew 47x over 6 months (254 → 11,954) | Investigate if lightweight items are being split from core product shipments. Each standalone = ~$5.50 avoidable cost. |

---

## 4. Known Limitations

- **Surcharge decomposition not possible.** Residential, fuel, and dimensional surcharges are embedded in `shipment_cost`. ShipStation does not expose these as separate columns.
- **No numeric shipping zone.** `shipping_region` is a derived macro-region from state, not the carrier's 1–8 zone system.
- **May 2026 is partial.** May figures are MTD. Per-shipment averages are valid; totals are not comparable to full months.

---

## Technical Appendix

Full SQL script: **`04_OUTPUT_FINAL/04a_SQL/05_shipping_cost_deep_dive.sql`**

```sql
-- =============================================================================
-- SHIPPING COST DEEP-DIVE ANALYSIS
-- Source:  dosedaily-prod.fct_fulfillments.v_shipments
-- Date:    2026-05-14
-- =============================================================================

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

-- MONTHLY TREND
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

-- WEEKLY TREND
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

-- CARRIER x MONTH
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

-- SERVICE CODE x CARRIER x MONTH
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

-- REGION x MONTH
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

-- WEIGHT BAND x MONTH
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

-- PERIOD COMPARISON (Recent 3m vs Prior 3m)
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

-- TOP COSTLIEST SERVICE CODES (Recent 3m)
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

-- Default: Monthly Trend
SELECT * FROM monthly_trend ORDER BY ship_month;

-- Uncomment for other result sets:
-- SELECT * FROM weekly_trend ORDER BY ship_week;
-- SELECT * FROM carrier_monthly ORDER BY ship_month, total_cost DESC;
-- SELECT * FROM service_monthly ORDER BY ship_month, total_cost DESC;
-- SELECT * FROM region_monthly ORDER BY ship_month, total_cost DESC;
-- SELECT * FROM weight_monthly ORDER BY ship_month, total_cost DESC;
-- SELECT * FROM carrier_period_comparison ORDER BY carrier_code_clean, period;
-- SELECT * FROM region_period_comparison ORDER BY shipping_region, period;
-- SELECT * FROM weight_period_comparison ORDER BY weight_band, period;
-- SELECT * FROM top_service_codes;
```
