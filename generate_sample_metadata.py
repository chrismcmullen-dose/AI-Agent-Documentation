#!/usr/bin/env python3
"""Generate sample metadata files for all dashboards so the homepage renders with realistic pips."""

import json
import os
import yaml
from datetime import datetime, timezone, timedelta
from pathlib import Path
import random

BASE_DIR = Path(__file__).parent
METADATA_DIR = BASE_DIR / "metadata"
YAML_PATH = BASE_DIR / "dashboards.yaml"

CADENCE_HOURS = {
    "live": 0.083,
    "hourly": 1,
    "daily": 24,
    "weekly": 168,
    "monthly": 720,
    "varies": 720,
}

os.makedirs(METADATA_DIR, exist_ok=True)

with open(YAML_PATH) as f:
    config = yaml.safe_load(f)

now = datetime.now(timezone.utc)

for section in config["sections"]:
    for dash in section["dashboards"]:
        cadence = dash.get("cadence", "daily")
        cadence_h = CADENCE_HOURS.get(cadence, 24)

        # Most dashboards fresh, a few watch, one stale for demo
        roll = random.random()
        if roll < 0.7:
            hours_ago = cadence_h * random.uniform(0.1, 0.8)
        elif roll < 0.9:
            hours_ago = cadence_h * random.uniform(1.0, 1.5)
        else:
            hours_ago = cadence_h * random.uniform(2.0, 3.0)

        last_refreshed = now - timedelta(hours=hours_ago)
        last_published = last_refreshed + timedelta(minutes=random.randint(5, 30))

        meta = {
            "dashboard_id": dash["id"],
            "last_refreshed": last_refreshed.isoformat(),
            "last_published_at": last_published.isoformat(),
            "row_count": random.randint(200, 50000),
            "error_rate_24h": round(random.uniform(0, 0.02), 4),
        }

        path = METADATA_DIR / f"{dash['id']}.json"
        with open(path, "w") as f:
            json.dump(meta, f, indent=2)
        print(f"  {dash['id']}: {cadence} → {hours_ago:.1f}h ago")

print(f"\nGenerated {sum(len(s['dashboards']) for s in config['sections'])} metadata files in {METADATA_DIR}")
