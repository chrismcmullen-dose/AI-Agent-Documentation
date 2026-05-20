#!/usr/bin/env python3
"""
purity_test.py — The Purity Test: Data Health Monitor

Checks all configured data sources against their expected cadence,
computes freshness status, and triggers Slack alerts when any source
goes stale (red).

Run on a 5-minute cron or scheduler:
  */5 * * * * python3 /path/to/purity_test.py

Monitored sources are defined in dashboards.yaml under purity_test_sources.

Slack integration:
  Set SLACK_WEBHOOK_URL env var pointing to the #data-alerts channel webhook.
  If unset, alerts print to stdout only.

BigQuery integration:
  Set GOOGLE_APPLICATION_CREDENTIALS to the service account key path.
  Uses the MCP cross-project service account for read access.
"""

import yaml
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
YAML_PATH = BASE_DIR / "dashboards.yaml"
PURITY_STATE_PATH = BASE_DIR / "metadata" / "purity_test_state.json"

CADENCE_SECONDS = {
    "real-time": 300,
    "live": 300,
    "5min": 300,
    "hourly": 3600,
    "daily": 86400,
    "weekly": 604800,
}


def load_config():
    with open(YAML_PATH) as f:
        return yaml.safe_load(f)


def check_source_freshness(source):
    """
    Check a data source's freshness. In production, this queries BigQuery
    for the MAX timestamp of the check_column in the check_table.

    For now, reads from a metadata file if available, or returns unknown.
    """
    meta_path = BASE_DIR / "metadata" / f"source-{source['name'].lower().replace(' ', '-').replace('(', '').replace(')', '')}.json"

    if meta_path.exists():
        with open(meta_path) as f:
            meta = json.load(f)
        return meta

    # Production implementation would query BigQuery:
    # SELECT MAX({check_column}) as last_sync
    # FROM `{dataset}.{check_table}`
    return None


def compute_status(last_sync_iso, expected_cadence):
    if not last_sync_iso:
        return "unknown", 0, 0

    last_sync = datetime.fromisoformat(last_sync_iso)
    if last_sync.tzinfo is None:
        last_sync = last_sync.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    age_seconds = (now - last_sync).total_seconds()
    cadence_seconds = CADENCE_SECONDS.get(expected_cadence, 86400)
    ratio = age_seconds / cadence_seconds

    if ratio < 1.0:
        return "fresh", age_seconds, ratio
    elif ratio <= 1.8:
        return "watch", age_seconds, ratio
    else:
        return "stale", age_seconds, ratio


def format_duration(seconds):
    if seconds < 60:
        return f"{int(seconds)}s"
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    if seconds < 86400:
        return f"{int(seconds // 3600)}h {int((seconds % 3600) // 60)}m"
    return f"{int(seconds // 86400)}d {int((seconds % 86400) // 3600)}h"


def send_slack_alert(stale_sources):
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("[WARN] SLACK_WEBHOOK_URL not set — printing alert to stdout only")
        return

    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🔴 Purity Test Alert — Stale Data Sources",
                "emoji": True,
            },
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "The following data sources have missed their expected refresh SLA:",
            },
        },
    ]

    for src in stale_sources:
        blocks.append(
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"*{src['name']}*\n"
                        f"Expected: {src['expected_cadence']} · "
                        f"Last sync: {src.get('last_sync', 'unknown')} · "
                        f"Age: {src.get('age_str', 'unknown')} · "
                        f"Ratio: {src.get('ratio', 0):.1f}x SLA"
                    ),
                },
            }
        )

    blocks.append(
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"Checked at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · The Dispensary Purity Test",
                }
            ],
        }
    )

    payload = json.dumps({"blocks": blocks}).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(req)
        print("[OK] Slack alert sent to #data-alerts")
    except Exception as e:
        print(f"[ERROR] Slack alert failed: {e}")


def load_previous_state():
    if PURITY_STATE_PATH.exists():
        with open(PURITY_STATE_PATH) as f:
            return json.load(f)
    return {}


def save_state(state):
    os.makedirs(PURITY_STATE_PATH.parent, exist_ok=True)
    with open(PURITY_STATE_PATH, "w") as f:
        json.dump(state, f, indent=2)


def generate_purity_html(results):
    """Generate the Purity Test dashboard HTML fragment for embedding."""
    rows = ""
    for r in results:
        pip_class = f"pip-{r['status']}"
        rows += f"""
        <tr class="purity-row purity-{r['status']}">
          <td><span class="pip {pip_class}"></span> {r['name']}</td>
          <td class="mono">{r.get('last_sync_display', 'N/A')}</td>
          <td class="mono">{r.get('age_str', 'N/A')}</td>
          <td class="mono">{r['expected_cadence']}</td>
          <td class="mono">{r.get('row_count_delta', 'N/A')}</td>
          <td class="mono">{r.get('error_rate', 'N/A')}</td>
        </tr>"""

    return f"""
    <table class="purity-table">
      <thead>
        <tr>
          <th>Source</th>
          <th>Last Sync</th>
          <th>Age</th>
          <th>Expected</th>
          <th>Row Δ (7d avg)</th>
          <th>Error Rate (24h)</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>"""


def main():
    config = load_config()
    sources = config.get("purity_test_sources", [])
    previous_state = load_previous_state()

    print(f"Purity Test — checking {len(sources)} sources")
    print("=" * 60)

    results = []
    stale_sources = []
    newly_stale = []

    for source in sources:
        meta = check_source_freshness(source)
        last_sync = meta.get("last_sync") if meta else None

        status, age_seconds, ratio = compute_status(last_sync, source["expected_cadence"])
        age_str = format_duration(age_seconds) if status != "unknown" else "N/A"

        result = {
            "name": source["name"],
            "dataset": source["dataset"],
            "expected_cadence": source["expected_cadence"],
            "status": status,
            "last_sync": last_sync,
            "last_sync_display": last_sync[:19] if last_sync else "N/A",
            "age_seconds": age_seconds,
            "age_str": age_str,
            "ratio": ratio,
            "row_count_delta": meta.get("row_count_delta", "N/A") if meta else "N/A",
            "error_rate": f"{meta.get('error_rate_24h', 0):.2%}" if meta else "N/A",
        }
        results.append(result)

        status_icon = {"fresh": "🟢", "watch": "🟡", "stale": "🔴", "unknown": "⚪"}.get(status, "⚪")
        print(f"  {status_icon} {source['name']:20s} | {status:7s} | age: {age_str:>10s} | cadence: {source['expected_cadence']}")

        if status == "stale":
            stale_sources.append(result)
            prev = previous_state.get(source["name"], {})
            if prev.get("status") != "stale":
                newly_stale.append(result)

    print("=" * 60)
    print(f"Fresh: {sum(1 for r in results if r['status'] == 'fresh')}")
    print(f"Watch: {sum(1 for r in results if r['status'] == 'watch')}")
    print(f"Stale: {sum(1 for r in results if r['status'] == 'stale')}")
    print(f"Unknown: {sum(1 for r in results if r['status'] == 'unknown')}")

    if newly_stale:
        print(f"\n⚠️  {len(newly_stale)} source(s) newly stale — sending Slack alert")
        send_slack_alert(newly_stale)

    current_state = {r["name"]: {"status": r["status"], "checked_at": datetime.now(timezone.utc).isoformat()} for r in results}
    save_state(current_state)

    purity_meta = {
        "dashboard_id": "purity-test-data-health",
        "last_refreshed": datetime.now(timezone.utc).isoformat(),
        "last_published_at": datetime.now(timezone.utc).isoformat(),
        "row_count": len(results),
        "error_rate_24h": 0.0,
        "sources": [{"name": r["name"], "status": r["status"]} for r in results],
        "has_stale": len(stale_sources) > 0,
    }
    meta_path = BASE_DIR / "metadata" / "purity-test-data-health.json"
    with open(meta_path, "w") as f:
        json.dump(purity_meta, f, indent=2)

    print(f"\nPurity Test state saved → {PURITY_STATE_PATH}")
    return 1 if stale_sources else 0


if __name__ == "__main__":
    sys.exit(main())
