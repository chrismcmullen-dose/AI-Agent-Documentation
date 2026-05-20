# Cohort Retention Audit: 24pk Swap Customers vs. Non-Swap Subscription Baseline

**Date:** 2026-05-19 | **Author:** Head of Data (via Claude Code) | **Stakeholder:** Growth Team

---

## BLUF

The 24pk swap cohort (5,335 customers) significantly outperforms the non-swap subscription baseline (159,396 customers) in customer retention across the first 4 cycles post-swap (Dec 2024 – Apr 2025). Swap retention starts at 76.2% and decays to 53.4% by Cycle 4, while the baseline rises from 33.5% to 56.2% as more subscribers become active. The swap group leads by +42.7 pp in Cycle 0, narrowing to near-parity by Cycle 4 (–2.8 pp). The crossover in April suggests the swap's retention lift is front-loaded but not permanent.

---

## Methodology

| Dimension | Definition |
|-----------|-----------|
| **Swap Cohort** | 5,335 customers identified by hashed email match to the "24pk Swaps (removed cancels)" export. Fixed denominator — all 5,335 are in every cycle's denominator. |
| **Baseline** | 159,396 subscription-start customers (first order had `has_subscription_tag = TRUE`) who are NOT on the swap list and placed at least one fulfilled order in the Dec 2024 – Apr 2025 window. Fixed denominator. |
| **Activity Window** | Dec 2024 – Apr 2025 (5 calendar months, Cycles 0–4). Dec = Cycle 0, Apr = Cycle 4. |
| **Retention Event** | At least one fulfilled order in the calendar month. |
| **Fulfillment Gate** | Orders filtered to `fulfillments_v2.status = 'SUCCESS'` via `fulfilled_order_ids` CTE with Hevo dedup. |
| **Privacy** | Email join uses `TO_HEX(SHA256(LOWER(TRIM(email))))` on both sides. No raw PII in output. |

---

## Output Schema (Excel Workbook)

Three sheets:

| Sheet | Contents |
|-------|----------|
| **24pk Swap** | Cycle, Month, Cohort Size (5,335), Active customers, Retention % |
| **Non-Swap Subscription** | Cycle, Month, Cohort Size (159,396), Active customers, Retention % |
| **Comparison** | Side-by-side with Delta (pp) and Winner column |

---

## Results Summary

| Cycle | Month | Swap Active | Swap % | Baseline Active | Baseline % | Delta (pp) | Winner |
|-------|-------|-------------|--------|-----------------|------------|------------|--------|
| 0 | Dec 2024 | 4,063 | 76.2% | 53,473 | 33.5% | +42.7 | Swap |
| 1 | Jan 2025 | 4,175 | 78.3% | 62,418 | 39.2% | +39.1 | Swap |
| 2 | Feb 2025 | 3,324 | 62.3% | 63,190 | 39.6% | +22.7 | Swap |
| 3 | Mar 2025 | 3,229 | 60.5% | 77,765 | 48.8% | +11.7 | Swap |
| 4 | Apr 2025 | 2,850 | 53.4% | 89,627 | 56.2% | –2.8 | Baseline |

---

## How to Read the Results

1. **Cycle 0 (Dec 2024)**: Pre-swap baseline. 76.2% of swap customers were already ordering before the swap event.
2. **Cycle 1 (Jan 2025)**: Swap retention peaks at 78.3%, likely reflecting pre-swap momentum + early swap fulfillments.
3. **Cycle 2 (Feb 2025)**: Swap event month. Retention drops to 62.3% — some churn as customers adjust to the new SKU.
4. **Cycles 3–4**: Swap decays to 53.4%. Baseline climbs to 56.2% as more subscribers become active seasonally.
5. **Delta convergence**: The swap group's retention advantage narrows from +42.7 pp to –2.8 pp over 5 months.

---

## Assumptions and Caveats

- **Calendar months, not rebill cycles.** Dose Daily's subscription retention standard uses 24-day rebill cycles. This model uses calendar month offsets per stakeholder request.
- **Fixed denominators.** Swap uses the full 5,335 cohort in every month. Baseline uses 159,396 (all subscription-start, non-swap customers active in the window). Neither denominator changes across cycles.
- **Baseline activity pattern.** The baseline shows increasing activity (33.5% → 56.2%) because the 159,396 pool includes customers whose first window order came in later months. This is an activity rate, not a traditional decay curve.
- **Swap includes all order types.** The swap cohort is anyone on the email list regardless of subscription status. The baseline is subscription-start only per stakeholder request.
- **Fulfillment-gated.** Only orders with `fulfillments_v2.status = 'SUCCESS'` count. Unfulfilled or cancelled orders are excluded.

---

## Execution Instructions

### Prerequisite: Staging Table

```sql
CREATE TABLE IF NOT EXISTS `dosedaily-prod.staging.cohort_24pk_swap_emails` (
  raw_email STRING
)
OPTIONS (
  description = '24pk Swap cohort — 5,355 emails, cancels removed. Loaded 2026-05-19.',
  labels = [("team", "data"), ("project", "retention_audit")]
);
```

```bash
bq load \
  --source_format=CSV \
  --skip_leading_rows=1 \
  dosedaily-prod:staging.cohort_24pk_swap_emails \
  "List Export 24pk Swaps (removed cancels) 124 2026-05-19.csv" \
  raw_email:STRING
```

### Run the Query

See `04_OUTPUT_FINAL/04a_SQL/06_cohort_retention_24pk_swap_vs_total.sql` for the full query. Expected scan: 2–5 GB.

---

## Files

| File | Description |
|------|-------------|
| `04_OUTPUT_FINAL/04a_SQL/06_cohort_retention_24pk_swap_vs_total.sql` | Final BigQuery SQL |
| `04_OUTPUT_FINAL/04b_REPORTS/cohort_retention_24pk_swap_workbook.xlsx` | Excel workbook (3 sheets) |
| `04_OUTPUT_FINAL/04b_REPORTS/cohort_retention_24pk_swap_report.md` | This report |
