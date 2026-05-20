# OKR Dashboard Layout Spec

**Dashboard:** OKR Tracker — 2026 1H Objectives | **Version:** v1 | **Date:** 2026-05-15

---

## Design System

Inherits the Dose V1 palette and typography from The Dispensary (`index.html`):

| Token | Value | Usage |
|-------|-------|-------|
| `--ink` | `#1B3A2A` | Primary text, masthead border |
| `--accent` | `#C45A3C` | Terra cotta accent, "Next 2 Weeks" border |
| `--green` | `#5A8A4A` | On Track status pip + badge |
| `--amber` | `#D4944C` | Behind status pip + badge |
| `--red` | `#C45A3C` | At Risk status pip + badge (pulsing) |
| `--card-bg` | `#F8FBF9` | Card backgrounds |
| `--cream` | `#F0F5F1` | Commentary box backgrounds |
| `--font-serif` | Fraunces | Headlines, body text, objectives |
| `--font-mono` | JetBrains Mono | Labels, badges, KR chips, metadata |

## Layout Structure

```
┌──────────────────────────────────────────────────────┐
│ MASTHEAD (sticky)                                    │
│ OKR Tracker | Period: 1H 2026 | Updated | Week | CM  │
├──────────────────────────────────────────────────────┤
│ BLUF CARD (dark ink background, radial glow)         │
│ Bottom Line Up Front executive summary               │
│ • 8 bullet points with colored status dots           │
├──────────────────────────────────────────────────────┤
│ SCOREBOARD (4-col grid)                              │
│ [ 9 Total ] [ 3 On Track ] [ 5 Behind ] [ 1 At Risk]│
├──────────────────────────────────────────────────────┤
│ §01 Healthy Aging Platform        4 objectives       │
│ ┌────────────────────────────────────────────────┐   │
│ │ OKR CARD                                       │   │
│ │ [Function] [Objective]        [Status Badge]   │   │
│ │                               [Owner]          │   │
│ │ ─── KR CHIP STRIP ──────────────────────────── │   │
│ │ [KR 1 • type] [KR 2 • type] [KR 3 • type]     │   │
│ │ ─── COMMENTARY GRID (2-col) ───────────────── │   │
│ │ │ Last 2 Weeks    │ Next 2 Weeks    │          │   │
│ │ │ • bullet list   │ • bullet list   │          │   │
│ └────────────────────────────────────────────────┘   │
│ ... (repeat per objective)                           │
├──────────────────────────────────────────────────────┤
│ §02 Customer Journey              2 objectives       │
│ ... (same card pattern)                              │
├──────────────────────────────────────────────────────┤
│ §03 Channel Expansion             2 objectives       │
│ ... (same card pattern)                              │
├──────────────────────────────────────────────────────┤
│ §04 JV · Manufacturing            1 objective        │
│ ... (same card pattern)                              │
├──────────────────────────────────────────────────────┤
│ FOOTER                                               │
│ Credits | Legend: [●On Track] [●Behind] [●At Risk]   │
└──────────────────────────────────────────────────────┘
```

## Component Inventory

| Component | Count | Description |
|-----------|-------|-------------|
| Masthead | 1 | Sticky header with period, date, week, user avatar |
| BLUF Card | 1 | Dark card with executive summary, colored dots per objective |
| Score Tile | 4 | Numeric summary tiles in 4-col grid |
| Taxonomy Section | 4 | Section headers with pip count chips |
| OKR Card | 9 | Full objective card with status, KRs, commentary |
| KR Chip | ~34 | Inline key result indicators with type label |
| Commentary Grid | 9 | 2-column grid with Last/Next 2 weeks narrative |
| Status Badge | 9 | Pill-shaped badges (on-track/behind/at-risk) |
| Footer | 1 | Credits + legend |

## Responsive Breakpoints

| Breakpoint | Adjustments |
|------------|-------------|
| ≤ 1100px | Scoreboard → 2-col, reduced padding |
| ≤ 720px | Scoreboard → 2-col, commentary → 1-col stack, masthead stacks vertically |

## Data Source

- **Primary:** `OKR Tracker.xlsx` → `OKR_Visualizer_v1.py` → `okr_data.json`
- **Refresh cadence:** Bi-weekly (manual xlsx update → re-run script)
- **Future:** BigQuery integration for quantitative KR current values
