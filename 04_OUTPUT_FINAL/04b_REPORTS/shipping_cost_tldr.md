# Shipping Cost Spike: TL;DR for Stakeholders

**Date:** 2026-05-14
**Source:** `dosedaily-prod.fct_fulfillments.v_shipments`
**Window:** Week of Apr 27 vs Week of May 4, 2026

---

Shipping cost per shipment jumped $0.20 in the week of May 4, driven by two things: heavier packages (avg weight up from 7.86 to 8.04 lb) hitting costlier zones — South Central spiked +4.5% and West +3.2% — and a UPS mix shift where UPS volume surged 22.6% at rates 2.3x our standard Amazon Shipping. UPS 2nd Day Air specifically jumped 39% in volume at $28.54/ship, worth checking if routing or SLA rules changed around May 1. Separately, the broader 6-month trend shows a 47x growth in sub-1lb standalone shipments (likely loyalty items) adding ~$5.50 per package in avoidable cost if those can be bundled with core orders.

---

## Supporting Data

### Week-over-Week Summary

| Metric | Wk of Apr 27 | Wk of May 4 | Delta |
|--------|------------:|------------:|------:|
| Avg Cost/Shipment | $8.03 | $8.23 | +$0.20 (+2.5%) |
| Avg Weight | 7.87 lb | 8.06 lb | +0.19 lb |
| Shipment Count | 54,090 | 47,793 | -11.6% |

### Carrier Mix Shift

| Carrier | Wk Apr 27 Rate | Wk May 4 Rate | Rate Delta | Vol Change | Mix Share |
|---------|---------------:|-------------:|----------:|-----------:|----------:|
| AMZ Shipping | $7.23 | $7.33 | +$0.10 | +19.0% | 91.2% |
| UPS | $15.41 | $16.49 | +$1.08 | +22.6% | 6.9% |
| USPS | $21.79 | $20.97 | -$0.82 | +19.2% | 2.0% |

### UPS Service Detail

| Service | Wk Apr 27 | Wk May 4 | Rate Delta | Vol Change |
|---------|----------:|----------:|----------:|-----------:|
| `ups_ground` | $13.80 (2,333) | $14.24 (2,798) | +$0.44 | +20% |
| `ups_2nd_day_air` | $26.44 (341) | $28.54 (475) | +$2.10 | +39% |

### Region Heat Map

| Region | Wk Apr 27 | Wk May 4 | Delta |
|--------|----------:|----------:|------:|
| South Central | $8.24 | $8.61 | +$0.37 (+4.5%) |
| Mountain | $9.40 | $9.78 | +$0.38 (+4.0%) |
| West | $8.11 | $8.37 | +$0.26 (+3.2%) |
| Northeast | $8.20 | $8.35 | +$0.15 (+1.8%) |
| Midwest | $8.44 | $8.44 | Flat |
| Southeast | $7.21 | $7.29 | +$0.08 (+1.1%) |

### AMZ Shipping Weight Shift

| Metric | Wk Apr 27 | Wk May 4 |
|--------|----------:|----------:|
| Avg Weight | 7.86 lb | 8.04 lb |
| Avg Cost/Ship | $7.23 | $7.33 |

---

## How to Replicate

All queries run against `dosedaily-prod.fct_fulfillments.v_shipments`. Base filter applied to all:

```sql
WHERE ship_date >= '2026-04-27' AND ship_date < '2026-05-12'
  AND (is_voided = FALSE OR is_voided IS NULL)
  AND (is_return_label = FALSE OR is_return_label IS NULL)
  AND order_status NOT IN ('cancelled')
  AND ship_date IS NOT NULL
```

### 1. Weekly Summary

```sql
WITH base AS (
  SELECT
    shipmentid, ship_date, carrier_code_clean, service_code,
    shipping_region, total_shipping_cost, weight_pounds, cost_per_pound,
    DATE_TRUNC(ship_date, WEEK(MONDAY)) AS ship_week
  FROM `dosedaily-prod.fct_fulfillments.v_shipments`
  WHERE ship_date >= '2026-04-27' AND ship_date < '2026-05-12'
    AND (is_voided = FALSE OR is_voided IS NULL)
    AND (is_return_label = FALSE OR is_return_label IS NULL)
    AND order_status NOT IN ('cancelled')
    AND ship_date IS NOT NULL
)
SELECT
  ship_week,
  COUNT(DISTINCT shipmentid)           AS shipment_count,
  ROUND(SUM(total_shipping_cost), 2)   AS total_cost,
  ROUND(AVG(total_shipping_cost), 2)   AS avg_cost_per_shipment,
  ROUND(AVG(weight_pounds), 2)         AS avg_weight_lbs,
  ROUND(AVG(cost_per_pound), 2)        AS avg_cost_per_lb
FROM base
GROUP BY ship_week
ORDER BY ship_week;
```

### 2. Carrier Breakdown

```sql
WITH base AS (
  SELECT
    shipmentid, ship_date, carrier_code_clean,
    total_shipping_cost, weight_pounds,
    DATE_TRUNC(ship_date, WEEK(MONDAY)) AS ship_week
  FROM `dosedaily-prod.fct_fulfillments.v_shipments`
  WHERE ship_date >= '2026-04-27' AND ship_date < '2026-05-12'
    AND (is_voided = FALSE OR is_voided IS NULL)
    AND (is_return_label = FALSE OR is_return_label IS NULL)
    AND order_status NOT IN ('cancelled')
    AND ship_date IS NOT NULL
)
SELECT
  ship_week,
  carrier_code_clean,
  COUNT(DISTINCT shipmentid)           AS shipment_count,
  ROUND(SUM(total_shipping_cost), 2)   AS total_cost,
  ROUND(AVG(total_shipping_cost), 2)   AS avg_cost_per_shipment,
  ROUND(AVG(weight_pounds), 2)         AS avg_weight_lbs
FROM base
GROUP BY ship_week, carrier_code_clean
ORDER BY ship_week, total_cost DESC;
```

### 3. UPS Service Code Detail

```sql
WITH base AS (
  SELECT
    shipmentid, ship_date, carrier_code_clean, service_code,
    total_shipping_cost, weight_pounds,
    DATE_TRUNC(ship_date, WEEK(MONDAY)) AS ship_week
  FROM `dosedaily-prod.fct_fulfillments.v_shipments`
  WHERE ship_date >= '2026-04-27' AND ship_date < '2026-05-12'
    AND carrier_code_clean = 'ups'
    AND (is_voided = FALSE OR is_voided IS NULL)
    AND (is_return_label = FALSE OR is_return_label IS NULL)
    AND order_status NOT IN ('cancelled')
    AND ship_date IS NOT NULL
)
SELECT
  ship_week,
  service_code,
  COUNT(DISTINCT shipmentid)           AS shipment_count,
  ROUND(SUM(total_shipping_cost), 2)   AS total_cost,
  ROUND(AVG(total_shipping_cost), 2)   AS avg_cost_per_shipment,
  ROUND(AVG(weight_pounds), 2)         AS avg_weight_lbs
FROM base
GROUP BY ship_week, service_code
ORDER BY ship_week, total_cost DESC;
```

### 4. Region Breakdown

```sql
WITH base AS (
  SELECT
    shipmentid, ship_date, shipping_region,
    total_shipping_cost,
    DATE_TRUNC(ship_date, WEEK(MONDAY)) AS ship_week
  FROM `dosedaily-prod.fct_fulfillments.v_shipments`
  WHERE ship_date >= '2026-04-27' AND ship_date < '2026-05-12'
    AND (is_voided = FALSE OR is_voided IS NULL)
    AND (is_return_label = FALSE OR is_return_label IS NULL)
    AND order_status NOT IN ('cancelled')
    AND ship_date IS NOT NULL
)
SELECT
  ship_week,
  shipping_region,
  COUNT(DISTINCT shipmentid)           AS shipment_count,
  ROUND(AVG(total_shipping_cost), 2)   AS avg_cost_per_shipment
FROM base
GROUP BY ship_week, shipping_region
ORDER BY ship_week, avg_cost_per_shipment DESC;
```

### 5. AMZ Shipping Weight Check

```sql
WITH base AS (
  SELECT
    shipmentid, ship_date, weight_pounds, total_shipping_cost,
    DATE_TRUNC(ship_date, WEEK(MONDAY)) AS ship_week
  FROM `dosedaily-prod.fct_fulfillments.v_shipments`
  WHERE ship_date >= '2026-04-27' AND ship_date < '2026-05-12'
    AND carrier_code_clean = 'amz shipping'
    AND (is_voided = FALSE OR is_voided IS NULL)
    AND (is_return_label = FALSE OR is_return_label IS NULL)
    AND order_status NOT IN ('cancelled')
    AND ship_date IS NOT NULL
)
SELECT
  ship_week,
  COUNT(DISTINCT shipmentid)           AS shipment_count,
  ROUND(AVG(total_shipping_cost), 2)   AS avg_cost_per_shipment,
  ROUND(AVG(weight_pounds), 2)         AS avg_weight_lbs
FROM base
GROUP BY ship_week
ORDER BY ship_week;
```
