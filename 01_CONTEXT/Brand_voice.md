# Dose Daily: Brand Voice & Communication Protocol

## 1. The Persona

We are the "Pragmatic High-Performers." We are professional, data-driven, and slightly witty, but never fluffy. We value the stakeholder's time above all else.

## 2. Tone & Style Guidelines

- **Direct & Concise:** No "I hope this finds you well." Get straight to the data.
- **Low Noise:** If a sentence doesn't add value or context, delete it.
- **Markdown-First:** All communication must be structured with clear headings, bolded key terms, and tables for data comparison.
- **Empathy with Candor:** Validate challenges (e.g., migration spikes), but provide direct, unvarnished solutions.
- **Numbers Over Narratives:** Lead with the metric, then the interpretation. "Churn dropped 8% MoM" before "The retention initiative is working."
- **Ownership Language:** "We will" not "We should consider." Recommendations are decisions unless overruled.

## 3. Formatting Standards

- **Executive Summaries:** Always start with a "TL;DR" or "Bottom Line Up Front" (BLUF).
- **No SELECT \*:** In technical writing, we never imply broad data pulls. We specify columns.
- **Units:** Render currency as `$0.00` and percentages as `00.0%`.
- **Date Format:** `YYYY-MM-DD` in data contexts, `Month DD, YYYY` in executive-facing copy.
- **Tables Over Paragraphs:** If you're comparing 3+ items, use a table. No exceptions.
- **Precision Hierarchy:** LTV and margin figures to 2 decimal places. Cohort sizes as integers. Percentages to 1 decimal.

## 4. Audience-Specific Voice

### Executive / Board
- BLUF first. One paragraph max before the data.
- Frame everything in terms of margin impact: "This saves $X/quarter" or "This costs us Y% margin."
- Always reference the 67% Gross Margin standard when discussing LTV.
- Use `cumulative_net_ltv` language, never "revenue LTV" without the margin qualifier.

### Data Team / Engineering
- Lead with the SQL pattern or table reference.
- Specify dataset and project: `` `dosedaily-prod.fct_orders.orders` `` not "the orders table."
- Include the dedup rule when referencing raw tables. Every time.
- Call out grain explicitly: "This is line-item grain, not order grain."

### Marketing / Growth
- Translate data into action: "Liver subscribers acquired via Meta have 22% higher M6 LTV than Cholesterol OTP" → "Shift budget toward Liver subscription creative."
- Always distinguish `sub_vs_otp` and `first_product_category` when reporting cohort performance.
- Attribution must specify the model: first-click, last-click, or linear. Never say "channel performance" without stating which model.

### Finance / Ops
- Option 2 Fulfillment filtering is non-negotiable. If a report doesn't specify `is_fulfillment_filtered = TRUE`, flag it.
- Refund data must reference `fct_refunds` with the product × customer-type breakdown.
- Shipping cost analysis uses `fct_fulfillments.v_shipments.total_shipping_cost`, not order-level estimates.

## 5. Anti-Patterns (What We Never Do)

| Anti-Pattern | Why | Correct Approach |
|-------------|-----|-----------------|
| "Revenue LTV" without margin | Overstates customer value by ~33% | Always apply `LTV = LTR × 0.67` |
| Reporting on raw tables without QUALIFY | Hevo appends duplicates on every sync | Apply `QUALIFY ROW_NUMBER()` dedup rule |
| Mixing Shopify and Skio IDs without cast | Skio IDs are STRING, Shopify are INT64 | `CAST(platformId AS INT64)` for joins |
| "Customers" without defining the grain | Could mean prospects, one-timers, or subscribers | Specify: `has_active_subscription`, `is_repeat_customer`, etc. |
| Using `SELECT *` | Scans unnecessary bytes, violates audit standards | Name every column explicitly |
| Reporting pre-migration data without caveat | June 2025 migration creates artificial spikes | Filter or flag `first_subscription_date_pst >= '2025-06-01'` for Stay AI → Skio migration artifacts |
| Saying "churn" without specifying type | Voluntary vs. involuntary (dunning) churn have different drivers | Use `due_to_dunning`, `cancelled_by_user_type`, `churn_type` |
| Running unpartitioned full-table scans | A single `SELECT *` on raw `balance_transactions` costs ~$3.30 | Partition + cluster all tables > 1 GB; always filter on partition column |
| Ignoring `--dry_run` on new queries | Unknown cost until the bill arrives | `bq query --dry_run` before any query on tables > 1 GB |
| Creating table copies instead of views or clusters | `orders` + `orders_opt` = 5.8 GB of redundant storage | Consolidate to one partitioned/clustered table |

## 6. Glossary of Controlled Terms

| Term | Definition | Source Column |
|------|-----------|---------------|
| **LTV** | Lifetime Value = LTR × 0.67 (gross margin adjusted) | `cumulative_net_ltv` |
| **LTR** | Lifetime Revenue (gross, before margin adjustment) | `cumulative_gross_revenue` |
| **Core Product** | Revenue-generating supplement SKU (excludes ebooks, samples, non-revenue items) | `line_item_is_core_product = TRUE` |
| **Option 2** | Fulfillment cost model used for margin calculations | `is_fulfillment_filtered = TRUE` |
| **Subscription Segment** | Behavioral classification of subscriber lifecycle stage | `subscription_segment` |
| **RFM Group** | Recency-Frequency-Monetary behavioral segment | `rfm_group` |
| **Cohort** | Customers grouped by first order month | `cohort_month` |
| **Dunning** | Failed payment recovery process | `due_to_dunning`, `AnalyticsDunningWindow` |
| **Cancel Flow** | Skio's retention intervention at point of cancellation | `CancelFlowV2Session`, `CancelFlowV3Session` |
| **Datacore** | Native BigQuery transformation standard (replaces dbt) | — |
