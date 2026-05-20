# Metrics Dictionary

**Owner:** Head of Data · **Datacore:** `dosedaily-prod` (GBQ) · **Status:** Canonical

This document is the single source of truth for KPI definitions at Dose Daily. Any dashboard, agent output, or report that deviates from these formulas is non-compliant and must be reconciled before distribution.

## Governing Principles

1. **LTV is Revenue-Based.** Lifetime Value at Dose Daily is reported on a **revenue basis** — the cumulative net revenue a customer has paid us. We do not apply a gross-margin coefficient to LTV in standard reporting. Contribution-margin views are derived downstream by Finance for payback modeling and are labeled explicitly when used.
2. **Cash-Flow Refund Standard.** Revenue is recognized net of refunds in the period the refund settles, not the period of the original order. We report what hit the bank.
3. **Option 2 Fulfillment Filter.** Orders are included only when `fulfillment_status` reflects a shipped, non-cancelled, revenue-eligible state per the Option 2 spec. Test orders, draft orders, and B2B/wholesale flows are excluded by default.
4. **Source of Truth.** `dosedaily-prod.fct_orders.orders` is the authoritative orders table. Klaviyo `Placed Order` events are not acceptable for financial KPIs.

---

## Core KPIs

### Net Revenue
The cash-basis top-line, post-refund, post-discount, pre-tax.

```
Net Revenue = SUM(gross_revenue)
            – SUM(order_total_discounts)
            – SUM(refunds_settled_in_period)
```

- Filter: Option 2 Fulfillment standard applied.
- Tax and tips are excluded.
- Refunds are attributed to the **settlement date**, not the original order date.

### LTV (Lifetime Value)
Per-customer cumulative Net Revenue. **This is the figure used for payback, CAC ratios, and finance reporting.**

```
LTV = SUM(Net Revenue) GROUP BY customer_id
```

- Reported on a revenue basis — no margin coefficient applied.
- Windowed variants (LTV-30, LTV-60, LTV-90, LTV-120, LTV-180) sum Net Revenue across days 0–N after the customer's first order. A customer is only included in an LTV-N window if their first order is ≥ N days old, so each window is fully observed.
- For a contribution-margin view, multiply by the current blended gross margin (reviewed quarterly by Finance) and label the output explicitly as **Contribution LTV** so it is not confused with the standard metric.

### CAC (Customer Acquisition Cost)
Fully-loaded paid media spend divided by net-new acquired customers in the same window.

```
CAC = (Paid Media Spend + Attributed Agency/Creative Fees)
    ÷ COUNT(DISTINCT customer_id WHERE customer_order_index = 1)
```

- Net-new = first order only (`customer_order_index = 1`).
- Spend includes platform fees; excludes salaried headcount.
- LTV:CAC is the headline efficiency ratio. Target ≥ 3.0 on a 12-month horizon.

### Retention M1 / M6
Subscription retention is measured on the **24-day rebill cycle**, not calendar months. "M1" = cycle 2 retained, "M6" = cycle 7 retained.

```
Retention M1 = COUNT(customers with a paid order in days 1–48 after first order)
             ÷ COUNT(customers with a first order in cohort window)

Retention M6 = COUNT(customers with a paid order in days 121–168 after first order)
             ÷ COUNT(customers with a first order in cohort window)
```

- Cohorts are defined by week of first order.
- A cycle counts as retained only if revenue settled (cash-flow standard); failed and refunded rebills do not count.

---

## Reporting Conventions

- All KPIs are reported on a **rolling 28-day** and **trailing 12-month** basis unless otherwise specified.
- Currency: USD. Timezone: America/Los_Angeles.
- Any KPI presented without the Option 2 filter must be labeled `[UNFILTERED]` in the report header.
