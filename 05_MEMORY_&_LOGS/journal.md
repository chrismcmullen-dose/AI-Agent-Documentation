# Engineering Changelog

## 2026-05-14 — Shipping Cost Deep-Dive Analysis
- **Agent:** Orchestrator → Data Engineer + Operations Analyst + Auditor
- **Scope:** 6-month ShipStation cost analysis (Nov 2025 – May 2026 MTD), isolating cost drivers by carrier, service code, region, and weight band
- **Trigger:** Business review flagged cost-per-shipment increase requiring root cause isolation
- **Outputs:**
  - `04a_SQL/05_shipping_cost_deep_dive.sql` — Master SQL with 10 modular CTEs (monthly/weekly trends, carrier/service/region/weight breakdowns, period comparisons)
  - `04b_REPORTS/shipping_cost_deep_dive_report.md` — Executive report with BLUF, 7 data sections, root cause matrix, technical appendix with full SQL
- **Key Findings:**
  - Avg cost/shipment rose $0.23 (+2.9%) from $7.92 (Dec 2025) to $8.15 (May 2026 MTD)
  - Primary driver: Amazon Shipping rate increase ($7.08 → $7.33, +3.5%) on 91% of volume
  - Secondary: Mountain (+3.1%) and South Central (+2.2%) region pressure
  - New signal: Sub-1lb shipments grew 47x — possible lightweight SKU unbundling adding ~12K incremental shipments/quarter
  - UPS 2nd Day Air at $26.10/ship (5,430 ships) identified as optimization target
  - Estimated annualized impact: ~$320K incremental cost if May rate holds
- **Data Safety:** PASS — no raw PII in any output; state-level geo only; voided/return shipments excluded
- **Partition Pruning:** Active — `ship_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 6 MONTH)`
- **Known Limitation:** Carrier surcharges (residential, fuel, dimensional) are embedded in `shipment_cost` — no breakout columns in ShipStation raw data
- **Status:** COMPLETE

## 2026-05-14 — Channel Economics Monthly Build (DRAFT)
- **Agent:** Orchestrator → Data Engineer + Financial Analyst + Brand Guardian
- **Scope:** Monthly channel economics for Jan 2025 – Apr 2026, per Brian Pizzitola request (Slack, May 14)
- **Attribution Model:** Triple Whale First-Click
- **Outputs:**
  - `04a_SQL/01_tw_first_click_by_channel.sql` — TW first-click by channel (Spend, Sessions, Conversions, CAC)
  - `04a_SQL/02_hdyhau_by_channel.sql` — HDYHAU survey-implied attribution by channel
  - `04a_SQL/03_meta_ads_monthly.sql` — Meta platform metrics (CPM, Impressions, Link Clicks, CTR, CPC, NC CVR, NC CPA)
  - `04a_SQL/04_channel_economics_combined.sql` — Combined master query with 67% margin payback logic
  - `04b_REPORTS/channel_economics_report.md` — Executive report with BLUF, schema verification checklist, dry-run estimate, full SQL appendix
  - `04c_VIZ/channel_economics_viz_specs.md` — 7 visualization specifications
- **Status:** DRAFT v3 — table sources confirmed, 7 column-level verifications remain
- **Key Decisions:**
  - NC CVR defined as `new_customer_orders / sessions` (confirmed with user)
  - Total CVR also included per Libby's request
  - HDYHAU spend allocation uses proportional survey-response share method
  - HDYHAU repeat-customer caveat flagged per Chris's Slack note to Libby
  - Spend source: `fct_marketing.combined_spend` (confirmed)
  - Sessions source: `fct_marketing.v_triple_whale_summary_metrics` (confirmed)
  - HDYHAU: UNION of `v_post_purchase_survey_fairing` + `v_post_purchase_survey_kno` (confirmed)
  - Validation cross-check: `fct_reporting.v_daily_kpis_cac_summary`
- **Dry-Run Estimate:** < 1.1 GB total scan, partition pruning active
- **Privacy Audit:** PASS — channel × month grain only, no PII in scope
- **Remaining:** 7 column-name verifications (see report checklist)

## 2026-05-14 — Slack Task Audit Executed
- **Agent:** Orchestrator
- **Scope:** 5-day Slack scan (May 9-14, 2026) covering DMs, Group DMs, @mentions, Asana notifications, channel posts
- **Output:** `04_OUTPUT_FINAL/04b_REPORTS/slack_task_audit_2026-05-14.md`
- **Result:** 14 open action items identified, 4 resolved items documented, full source traces appended
- **Key Findings:**
  - 2 URGENT items (Channel Economics spreadsheet, HDYHAU data send) — both from May 14
  - 1 OVERDUE item (Loyalty Gifting Test Re-bill data — due May 12)
  - Gorgias ticket inflation (~38K fake tickets in Apr '26) flagged as cross-functional issue requiring Decagon discussion
  - 8 unique stakeholders surfaced: Brian Pizzitola, Libby Knowles, Jess OBryan, Ari Jessel, David Hamilton, Courtney Cattaneo, Daley Meistrell, Thomas Lalas
