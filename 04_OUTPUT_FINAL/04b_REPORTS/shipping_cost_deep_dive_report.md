# Shipping Cost Deep-Dive: Root Cause Analysis

**Date:** 2026-05-14
**Prepared for:** Principal Data Engineer & Operations Team
**Data Source:** `dosedaily-prod.fct_fulfillments.v_shipments`
**Analysis Window:** November 2025 – May 2026 (6 months, partition-pruned)
**PII Status:** Clean — no raw addresses, emails, or phone numbers in output. State-level geo only.

---

## BLUF (Bottom Line Up Front)

**Average cost per shipment has risen $0.23 (+2.9%) from $7.92 in December 2025 to $8.15 in May 2026 MTD.** The primary driver is a rate increase on Amazon Shipping, which handles 91% of volume and saw a $0.14/shipment increase. Secondary drivers are geographic mix shifts toward costlier zones (Mountain +3.1%, South Central +2.2%) and an emerging package mix change — sub-1lb shipments exploded 26x–80x in volume, suggesting lightweight SKUs (samples, ebooks, or ancillary items) are being fulfilled separately. Carrier surcharges cannot be decomposed — they are embedded in `shipment_cost` with no breakout columns in ShipStation.

**Estimated annualized impact of the trend: ~$320K in incremental shipping cost** if the May rate ($8.15/shipment) holds against the December baseline across ~200K monthly shipments.

---

## 1. Monthly Trend

| Month | Shipments | Total Cost | Avg Cost/Ship | Avg Weight (lb) | Cost/lb | Customer Paid | Margin Gap |
|-------|----------:|----------:|-------------:|-----------:|-------:|-------------:|----------:|
| Nov 2025 | 123,108 | $984,237 | $7.99 | 8.27 | $1.04 | $10,968 | $973,269 |
| Dec 2025 | 231,951 | $1,837,100 | $7.92 | 8.25 | $1.03 | $20,486 | $1,816,614 |
| Jan 2026 | 219,965 | $1,752,092 | $7.97 | 8.21 | $1.05 | $20,631 | $1,731,461 |
| Feb 2026 | 191,989 | $1,532,041 | $7.98 | 8.21 | $1.05 | $17,794 | $1,514,247 |
| **Mar 2026** | **212,126** | **$1,707,738** | **$8.05** | **8.23** | **$1.06** | **$17,176** | **$1,690,562** |
| **Apr 2026** | **218,469** | **$1,747,396** | **$8.00** | **7.81** | **$1.44** | **$12,447** | **$1,734,949** |
| **May 2026*** | **95,832** | **$780,649** | **$8.15** | **8.08** | **$1.12** | **$5,681** | **$774,968** |

*May is month-to-date (partial).

**Key signals:**
- March is the inflection point — first month avg cost/shipment broke $8.00.
- April's cost/lb spiked to $1.44 (vs ~$1.05 baseline) driven by a weight drop to 7.81 lb, suggesting a mix shift toward lighter packages.
- May MTD is running at $8.15 — the highest rate in the window.
- Insurance cost is $0.00 across all months — this is not a cost driver.
- Customer-paid shipping covers less than 1% of actual shipping cost.

---

## 2. Carrier Breakdown (Recent 3m vs Prior 3m)

| Carrier | Period | Shipments | Total Cost | Avg Cost/Ship | Avg Wt (lb) | Cost/lb | Delta |
|---------|--------|----------:|----------:|-------------:|-----------:|-------:|------:|
| **AMZ Shipping** | Prior 3m | 602,050 | $4,283,338 | $7.11 | 8.22 | $0.92 | — |
| **AMZ Shipping** | Recent 3m | 578,060 | $4,191,351 | **$7.25** | 8.04 | $1.09 | **+$0.14 (+2.0%)** |
| UPS | Prior 3m | 47,402 | $717,359 | $15.33 | 8.33 | $1.94 | — |
| UPS | Recent 3m | 41,917 | $645,256 | $15.39 | 8.33 | $2.15 | +$0.06 (+0.4%) |
| USPS | Prior 3m | 12,097 | $262,598 | $21.71 | 7.86 | $3.29 | — |
| USPS | Recent 3m | 11,908 | $241,067 | $20.24 | 7.78 | $3.27 | -$1.47 (-6.8%) |
| FedEx | Prior 3m | 6 | $285 | $47.47 | 8.33 | — | Negligible |

**Analysis:**
- **Amazon Shipping is the story.** At 91% of shipments, the $0.14/unit increase translates to **~$80K incremental cost per quarter.**
- UPS held relatively flat (+$0.06). The cost premium over AMZ is 2.1x ($15.39 vs $7.25) — any volume migration toward UPS amplifies the blended rate.
- USPS actually decreased by $1.47/shipment — likely a service mix shift (Priority Mail dropped, Ground Advantage grew).
- FedEx is immaterial (6 shipments in prior period, 0 in recent).

---

## 3. Carrier × Month Trend (Amazon Shipping Focus)

| Month | AMZ Ship/Unit | UPS Ship/Unit | USPS Ship/Unit | AMZ Volume Share |
|-------|-------------:|-------------:|---------------:|----------------:|
| Nov 2025 | $7.13 | $15.33 | $22.77 | 90.9% |
| Dec 2025 | $7.08 | $14.59 | $23.15 | 91.0% |
| Jan 2026 | $7.12 | $15.46 | $20.21 | 90.9% |
| Feb 2026 | $7.17 | $15.57 | $20.37 | 91.4% |
| **Mar 2026** | **$7.27** | $15.24 | $20.12 | 91.3% |
| **Apr 2026** | **$7.23** | $15.21 | $19.85 | 91.6% |
| **May 2026*** | **$7.33** | $15.83 | $21.10 | 91.6% |

**Amazon Shipping climbed $0.25/shipment from Dec ($7.08) to May ($7.33) — a 3.5% rate increase over 5 months.** This is the single largest dollar contributor to the overall trend. May is also showing a UPS spike to $15.83, worth monitoring.

---

## 4. Region Breakdown (Recent 3m vs Prior 3m)

| Region | Prior Avg | Recent Avg | Delta | Delta % | Recent Volume |
|--------|----------:|----------:|------:|--------:|-------------:|
| Mountain | $9.07 | $9.35 | +$0.28 | **+3.1%** | 32,565 |
| South Central | $8.16 | $8.34 | +$0.18 | **+2.2%** | 81,384 |
| Southeast | $7.10 | $7.23 | +$0.13 | +1.8% | 157,350 |
| Midwest | $8.23 | $8.33 | +$0.10 | +1.2% | 111,367 |
| Northeast | $8.16 | $8.21 | +$0.05 | +0.6% | 123,016 |
| West | $8.08 | $8.01 | -$0.07 | -0.9% | 125,820 |
| Other | $29.32 | $28.05 | -$1.27 | -4.3% | 383 |

**Mountain and South Central are the hottest zones.** Mountain has the highest per-shipment cost ($9.35) and the steepest increase (+3.1%). South Central's volume (81K shipments) makes its +$0.18 increase material. West actually improved — possibly reflecting renegotiated AMZ Shipping rates from West Coast fulfillment centers.

---

## 5. Weight Band Breakdown (Recent 3m vs Prior 3m)

| Weight Band | Prior Ships | Recent Ships | Volume Change | Prior Avg | Recent Avg | Delta |
|-------------|----------:|------------:|-------------:|----------:|----------:|------:|
| 0–0.5 lb | 156 | 4,132 | **+2,549%** | $4.99 | $5.55 | +$0.56 |
| 0.5–1 lb | 98 | 7,822 | **+7,882%** | $13.29 | $5.92 | -$7.37 |
| 1–2 lb | 665 | 662 | -0.5% | $11.77 | $12.23 | +$0.46 |
| 2–3 lb | 20 | 241 | +1,105% | $12.42 | $12.67 | +$0.25 |
| 3–5 lb | 237 | 1,012 | +327% | $17.01 | $10.08 | -$6.93 |
| **5+ lb** | **660,379** | **618,016** | **-6.4%** | **$7.95** | **$8.07** | **+$0.12** |

**The 5+ lb band is where the money is** — 98%+ of shipments. Its $0.12 increase (+1.5%) on 618K shipments = ~$74K incremental cost in the recent period alone.

**The lightweight explosion is a new signal.** Sub-1 lb shipments grew from 254 to 11,954 — a 47x increase. This suggests a fulfillment process change: lightweight items (ebooks? samples? inserts?) are being shipped as standalone packages instead of bundled with core product. At $5.55–$5.92 per shipment, each standalone lightweight fulfillment is pure incremental cost if these items were previously bundled.

---

## 6. Top Service Codes by Spend (Recent 3 Months)

| Rank | Carrier | Service Code | Shipments | Total Cost | Avg Cost/Ship | Avg Wt (lb) |
|-----:|---------|-------------|----------:|----------:|-------------:|-----------:|
| 1 | AMZ Shipping | `amazon_shipping_standard` | 578,060 | $4,191,351 | $7.25 | 8.04 |
| 2 | UPS | `ups_ground` | 36,459 | $501,570 | $13.76 | 8.21 |
| 3 | USPS | `usps_priority_mail` | 10,160 | $214,516 | $21.11 | 7.69 |
| 4 | UPS | `ups_2nd_day_air` | 5,430 | $141,711 | $26.10 | 9.11 |
| 5 | USPS | `usps_ground_advantage` | 1,621 | $25,719 | $15.87 | 8.90 |
| 6 | UPS | `ups_next_day_air` | 21 | $1,459 | $69.46 | 13.71 |
| 7 | USPS | `usps_first_class_mail` | 111 | $605 | $5.45 | 0.26 |

**82% of total cost flows through a single service code:** `amazon_shipping_standard`. UPS Ground is 10% of cost at nearly 2x the rate. UPS 2nd Day Air ($26.10/ship) handles 5,430 shipments — worth auditing whether these need expedited service or could shift to ground.

---

## 7. Root Cause Summary & Recommendations

| # | Root Cause | Impact | Evidence | Recommendation |
|---|-----------|--------|----------|----------------|
| 1 | **AMZ Shipping rate increase** | ~$80K/quarter | $7.08 → $7.33 per shipment (+3.5%) Dec→May | Engage Amazon Shipping rep on rate card review. Benchmark against UPS/USPS for same-zone standard ground. |
| 2 | **Lightweight SKU unbundling** | New cost center: ~12K ships/quarter at $5.50 avg | Sub-1lb shipments grew 47x (254 → 11,954) | Investigate fulfillment workflow — are lightweight items (ebooks, samples) being split into standalone shipments? Bundle with core product orders where possible. |
| 3 | **Mountain/South Central zone pressure** | +$0.18–$0.28/ship on 114K combined shipments | Mountain +3.1%, South Central +2.2% | Evaluate whether a secondary fulfillment center closer to Mountain/South Central zones would offset zone-based rate increases. |
| 4 | **UPS 2nd Day Air volume** | $141K in 3 months at $26.10 avg | 5,430 shipments — 3.6x the standard rate | Audit which orders require 2-day shipping. Shift to ground where SLA allows. Potential savings: ~$70K/quarter if 50% eligible for ground. |
| 5 | **Near-zero shipping revenue recovery** | <1% of cost recovered from customers | Customer paid $35K vs $5.1M actual cost in recent 3m | Not necessarily actionable (brand strategy), but the margin gap is widening as rates increase. |

---

## 8. Known Limitations

1. **Surcharge decomposition not possible.** Residential, fuel, and dimensional surcharges are baked into `shipment_cost`. ShipStation does not expose these as separate columns. To decompose surcharges, carrier invoices would need to be matched at the tracking-number level.
2. **No numeric shipping zone.** The `shipping_region` field is a derived macro-region from state, not the carrier's 1–8 zone system. True zone-level analysis requires matching origin ZIP (warehouse) to destination ZIP against carrier zone charts.
3. **May 2026 is partial month.** May figures represent MTD through the query run date and should not be compared to full months on an absolute basis. Per-shipment averages are valid.
4. **Insurance is $0.** Insurance cost was zero across all months — this line item is not contributing to the increase.

---

## Technical Appendix

The full SQL script used for this analysis is located at:

**`04_OUTPUT_FINAL/04a_SQL/05_shipping_cost_deep_dive.sql`**

```sql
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
```
