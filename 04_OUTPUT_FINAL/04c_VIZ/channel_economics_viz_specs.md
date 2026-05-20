# Visualization Specifications — Channel Economics Monthly

**Report:** Channel Economics Jan 2025 – Apr 2026  
**Output Format:** Google Sheets charts or Looker Studio panels  
**Date:** 2026-05-14

---

## VIZ 1: Monthly Spend by Channel (TW First-Click)

| Property | Value |
|----------|-------|
| Type | Stacked bar chart |
| X-Axis | `report_month` (Jan 2025 – Apr 2026) |
| Y-Axis | `tw_spend` ($) |
| Color | By `channel` |
| Labels | Show total spend above each bar |
| Format | Currency `$0.0K` |
| Sort | Chronological |

**Purpose:** Show spend allocation across channels over time. Identify channel concentration risk.

---

## VIZ 2: CAC Trend by Channel (TW First-Click)

| Property | Value |
|----------|-------|
| Type | Line chart (multi-series) |
| X-Axis | `report_month` |
| Y-Axis | `tw_cac` ($) |
| Series | One line per `channel` |
| Reference Line | Blended CAC target (horizontal) |
| Format | Currency `$0.00` |

**Purpose:** Track acquisition cost efficiency by channel. Flag channels trending above target.

---

## VIZ 3: TW vs. HDYHAU Attribution Comparison

| Property | Value |
|----------|-------|
| Type | Grouped bar chart |
| X-Axis | Channel (matched across TW and HDYHAU labels) |
| Y-Axis | NC Conversions (count) |
| Groups | `tw_nc_conversions` vs. `hdyhau_nc_conversions` |
| Period | Selectable month filter |
| Format | Integer |

**Purpose:** Expose attribution model divergence. Where TW and HDYHAU disagree on channel credit signals survey response bias or tracking gaps.

---

## VIZ 4: Meta Funnel Metrics (Monthly)

| Property | Value |
|----------|-------|
| Type | Combo chart (bars + lines) |
| X-Axis | `report_month` |
| Bar (Left Y) | `meta_spend` ($) |
| Line 1 (Right Y) | `meta_cpm` ($) |
| Line 2 (Right Y) | `meta_cpc` ($) |
| Format | Currency on both axes |

**Purpose:** Overlay spend volume against efficiency metrics. Rising CPM with flat CPC indicates creative fatigue.

---

## VIZ 5: Meta Conversion Rates (NC CVR vs. Total CVR)

| Property | Value |
|----------|-------|
| Type | Dual-line chart |
| X-Axis | `report_month` |
| Line 1 | `meta_nc_cvr` (%) |
| Line 2 | `meta_total_cvr` (%) |
| Format | Percentage `0.0%` |
| Annotation | Flag months where gap widens (reactivation signal) |

**Purpose:** Measure new-customer vs. total conversion efficiency. Widening gap between Total CVR and NC CVR suggests Meta is re-engaging existing customers rather than acquiring new ones.

---

## VIZ 6: CAC:LTV Ratio Heatmap

| Property | Value |
|----------|-------|
| Type | Heatmap / conditional-format table |
| Rows | Channels |
| Columns | Months (Jan 2025 – Apr 2026) |
| Cell Value | `cac_to_ltv_ratio` |
| Color Scale | Green (≤ 0.33) → Yellow (0.34–0.99) → Red (≥ 1.0) |
| Format | Ratio `0.00x` |

**Purpose:** At-a-glance payback health across all channels and months. Green = 3:1+ LTV:CAC. Red = not paying back within period.

---

## VIZ 7: HDYHAU Response Distribution (Pie/Donut)

| Property | Value |
|----------|-------|
| Type | Donut chart |
| Segments | `hdyhau_channel` |
| Value | `hdyhau_respondents` (count) |
| Period | Selectable month filter |
| Format | Percentage labels on segments |

**Purpose:** Show survey sentiment distribution. Track shifts in self-reported discovery channel over time.

---

## Implementation Notes

- All charts should use the Dose Daily color palette (if defined in brand guidelines).
- Monthly labels formatted as `MMM 'YY` (e.g., `Jan '25`).
- Currency formatted as `$0.00` or `$0.0K` depending on scale.
- Percentages as `0.0%`.
- All charts must specify the attribution model in the subtitle: "Attribution: TW First-Click" or "Source: HDYHAU Survey".
