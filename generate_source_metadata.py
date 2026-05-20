#!/usr/bin/env python3
"""Generate sample source metadata for Purity Test demo. Simulates realistic freshness states."""

import json
import os
import yaml
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
METADATA_DIR = BASE_DIR / "metadata"

with open(BASE_DIR / "dashboards.yaml") as f:
    config = yaml.safe_load(f)

CADENCE_HOURS = {
    "real-time": 0.083,
    "hourly": 1,
    "daily": 24,
    "weekly": 168,
}

now = datetime.now(timezone.utc)

for source in config.get("purity_test_sources", []):
    name_slug = source["name"].lower().replace(" ", "-").replace("(", "").replace(")", "")
    cadence_h = CADENCE_HOURS.get(source["expected_cadence"], 24)

    roll = random.random()
    if roll < 0.6:
        hours_ago = cadence_h * random.uniform(0.1, 0.7)
    elif roll < 0.85:
        hours_ago = cadence_h * random.uniform(1.0, 1.6)
    else:
        hours_ago = cadence_h * random.uniform(2.0, 4.0)

    last_sync = now - timedelta(hours=hours_ago)
    avg_rows = random.randint(1000, 50000)
    delta_pct = random.uniform(-0.15, 0.25)

    meta = {
        "source": source["name"],
        "last_sync": last_sync.isoformat(),
        "row_count_current": avg_rows,
        "row_count_7d_avg": int(avg_rows / (1 + delta_pct)),
        "row_count_delta": f"{delta_pct:+.1%}",
        "error_rate_24h": round(random.uniform(0, 0.03), 4),
    }

    path = METADATA_DIR / f"source-{name_slug}.json"
    with open(path, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"  {source['name']}: {hours_ago:.1f}h ago")

print("Done.")
