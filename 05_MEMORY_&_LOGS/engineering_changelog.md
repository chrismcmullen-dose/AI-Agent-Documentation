# Engineering Changelog

---

## 2026-05-19 — Cohort Retention Audit: 24pk Swap vs. Non-Swap Subscription Baseline

**Author:** Chris McMullen (via Claude Code)

**What:** Built a BigQuery SQL model comparing calendar-month customer activity rates for the 24pk swap cohort (5,335 customers) against non-swap subscription-start customers active in the same window. SHA-256 hashed email joins, fulfillment-gated orders, fixed cohort denominators.

**Approach:** Calendar-month activity rates (not cohort-age retention). Swap denominator = full 5,335. Baseline denominator = 159,396 subscription-start, non-swap customers who ordered at least once in the window. Fulfillment gate via `fulfillments_v2.status = 'SUCCESS'` with Hevo dedup.

**Files created:**
- `04_OUTPUT_FINAL/04a_SQL/06_cohort_retention_24pk_swap_vs_total.sql` — final calendar-month activity query
- `04_OUTPUT_FINAL/04b_REPORTS/cohort_retention_24pk_swap_report.md` — executive report with BLUF, methodology, results, caveats
- `04_OUTPUT_FINAL/04b_REPORTS/cohort_retention_24pk_swap_workbook.xlsx` — Excel workbook (3 sheets: Swap, Baseline, Comparison)

**Prerequisite:** Cohort CSV loaded to `dosedaily-prod.staging.cohort_24pk_swap_emails` (5,355 rows, loaded 2026-05-19).

**Final output:** 5-cycle customer retention (Dec 2024 – Apr 2025). Swap outperforms baseline by +11.7 to +42.7 pp in Cycles 0–3. Baseline overtakes by +2.8 pp in Cycle 4 (Apr 2025).

---

## 2026-05-15 — OKR Tracker Dashboard v1

**Author:** Chris McMullen (via Claude Code)

**What:** Built an automated OKR visual tracker consolidating bi-weekly qualitative updates with quantitative performance metrics from `OKR Tracker.xlsx`. Dashboard uses the same Dose V1 design system (Fraunces/JetBrains Mono, forest green palette, status pips) as The Dispensary homepage.

**Data transformation:**
- Wide-to-long conversion of 10 bi-weekly commentary periods (cols G-Z) into 52 historical log entries
- 9 objectives extracted across 4 taxonomy sections (Healthy Aging Platform, Customer Journey, Channel Expansion, JV)
- 34 key results mapped from performance summary sheet
- Status mapping: On Track (3), Behind (5), At Risk (1)

**Files created:**
- `04_OUTPUT_FINAL/04a_SCRIPTS/OKR_Visualizer_v1.py` — extraction, transformation, JSON export
- `04_OUTPUT_FINAL/04c_VIZ/okr_tracker.html` — visual dashboard with BLUF, scoreboard, OKR cards, commentary grids
- `04_OUTPUT_FINAL/04c_VIZ/okr_data.json` — structured data export (objectives, key results, long-form log)
- `04_OUTPUT_FINAL/04b_REPORTS/OKR_Performance_Summary_Wk20.md` — executive report with technical appendix
- `04_OUTPUT_FINAL/04c_VIZ/OKR_Dashboard_Layout.md` — visualization specs

**Validation:** 9 OKR cards, 4 taxonomy sections, 9 commentary grids, footer, scoreboard — all rendering correctly. DOM check: 4695px scroll height.

---

## 2026-05-14 — The Dispensary Homepage v1

**Author:** Chris McMullen (via Claude Code)

**What:** Built the DoseDaily analytics homepage ("The Dispensary") as a config-driven static page with 22 dashboards across 6 taxonomy sections, an agent input slot, live data-health monitoring via the Purity Test, and full search/filter functionality.

**Files created:**
- `dashboards.yaml` — master config for all dashboards, sources, and agent chips
- `build_homepage.py` — YAML reader + freshness computer + HTML renderer
- `index.html` — rendered homepage (Fraunces/JetBrains Mono, warm paper aesthetic)
- `purity_test.py` — data source health monitor with Slack alerting
- `metadata/` — per-dashboard and per-source freshness JSON files
- `generate_sample_metadata.py`, `generate_source_metadata.py` — demo data generators
- `04_OUTPUT_FINAL/04b_REPORTS/The_Dispensary_Build_Summary.md` — full build report

**Stubbed for v2:** Agent endpoint (POST /api/agent/ask), BigQuery live queries in Purity Test, Slack webhook integration, production dashboard URLs.

**Validation:** All §10 checks pass — 22 dashboards, computed pips, search filter, ⌘+K, chip handlers, featured card treatment, responsive layout.
