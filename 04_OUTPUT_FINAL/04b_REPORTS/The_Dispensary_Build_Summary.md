# The Dispensary — Build Summary

**Date:** 2026-05-14
**Owner:** Chris McMullen
**Status:** v1 Complete — ready for integration testing

---

## BLUF

The Dispensary homepage is built, config-driven, and validated. All 22 dashboards render from `dashboards.yaml` with computed freshness pips. The Purity Test monitor checks 10 data sources and will fire Slack alerts when any source goes stale. Agent input is wired with a stub backend, ready for the real endpoint swap.

---

## What Was Built

| Artifact | Path | Purpose |
|----------|------|---------|
| Dashboard config | `dashboards.yaml` | All 22 dashboards, 6 taxonomy sections, 10 Purity Test sources, 4 agent chips |
| Homepage builder | `build_homepage.py` | Reads YAML + metadata, computes freshness, renders `index.html` |
| Homepage output | `index.html` | Static HTML/CSS/JS — Fraunces serif, JetBrains Mono, warm paper aesthetic |
| Purity Test monitor | `purity_test.py` | Checks source freshness, triggers Slack alerts, updates metadata |
| Sample data generators | `generate_sample_metadata.py`, `generate_source_metadata.py` | Demo data for all 22 dashboards and 10 sources |
| Metadata directory | `metadata/` | Per-dashboard and per-source JSON freshness files |

## Taxonomy Sections (22 dashboards)

| Section | Dashboards | Featured |
|---------|-----------|----------|
| §01 The Daily Dose | 3 | Omnichannel Executive Summary |
| §02 DTC Stream | 4 | — |
| §03 The Amazon Aisle | 3 | — |
| §04 The Retail Shelf | 3 | — |
| §05 Ops & Care | 4 | — |
| §06 The Lab | 5 | The Purity Test (FLAGSHIP) |

## Purity Test — Monitored Sources (10)

Shopify, Amazon SP-API, Skio, Klaviyo, BigQuery (Prod), SPINS, Triple Whale, ShipStation, Gorgias, Google Analytics.

## Validation Checklist (§10) — All Pass

- [x] All 22 dashboards present with URLs
- [x] Status pips computed from metadata (not hardcoded)
- [x] Purity Test card pip reflects source health
- [x] Search filter hides cards, preserves section structure, hides empty sections
- [x] ⌘+K focuses search input
- [x] Agent chips fill input without auto-submit
- [x] Featured cards: only Omnichannel Exec Summary + Purity Test get inverted treatment
- [x] Responsive: 3-col > 2-col at <1100px > 1-col at <720px
- [x] No broken link hrefs

## What's Stubbed (v1 → v2)

1. **Agent endpoint** — `POST /api/agent/ask` returns a "coming soon" fallback with suggested dashboard links. Swap in the real backend by implementing the endpoint; the frontend is already wired.
2. **Dashboard URLs** — Slug-based placeholders (e.g., `/dashboards/shopify-web-performance`). Update in `dashboards.yaml` when real routes are known.
3. **Slack webhook** — Set `SLACK_WEBHOOK_URL` env var to the `#data-alerts` channel incoming webhook.
4. **BigQuery live queries** — `purity_test.py` reads from local metadata files. Production version should query `MAX(timestamp)` against each source's check table.

## Metadata Contract

Each dashboard emits a JSON file to `metadata/{dashboard-id}.json`:

```json
{
  "dashboard_id": "omnichannel-executive-summary",
  "last_refreshed": "2026-05-12T06:00:00-07:00",
  "last_published_at": "2026-05-12T06:15:00-07:00",
  "row_count": 1547,
  "error_rate_24h": 0.0
}
```

Freshness ratio = `(now - last_refreshed) / expected_cadence`:
- < 1.0 → Fresh (green pip with halo)
- 1.0–1.8 → Watch (amber pip)
- > 1.8 → Stale (red pulsing pip)

## Run Commands

```bash
# Generate sample data (demo only)
python3 generate_sample_metadata.py
python3 generate_source_metadata.py

# Build the homepage
python3 build_homepage.py

# Run Purity Test (production: cron every 5 min)
python3 purity_test.py

# Serve locally
python3 -m http.server 8090
```
