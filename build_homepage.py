#!/usr/bin/env python3
"""
build_homepage.py — The Dispensary Homepage Builder

Reads dashboards.yaml, computes freshness pips from metadata files,
and renders index.html as a config-driven static page.

Metadata contract:
  Each dashboard emits a JSON file to /metadata/{dashboard-id}.json with:
  {
    "dashboard_id": "omnichannel-executive-summary",
    "last_refreshed": "2026-05-12T06:00:00-07:00",
    "last_published_at": "2026-05-12T06:15:00-07:00",
    "row_count": 1547,
    "error_rate_24h": 0.0
  }

  If metadata is missing, the dashboard renders with a "unknown" status.

Freshness computation (§6):
  ratio = (now - last_refreshed) / expected_cadence_seconds
  < 1.0  → fresh (green)
  1.0–1.8 → watch (amber)
  > 1.8  → stale (red, pulsing)
"""

import yaml
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
YAML_PATH = BASE_DIR / "dashboards.yaml"
METADATA_DIR = BASE_DIR / "metadata"
OUTPUT_PATH = BASE_DIR / "index.html"

CADENCE_SECONDS = {
    "live": 300,
    "hourly": 3600,
    "daily": 86400,
    "weekly": 604800,
    "monthly": 2592000,
    "varies": 2592000,
}


def load_config():
    with open(YAML_PATH, "r") as f:
        return yaml.safe_load(f)


def load_metadata(dashboard_id):
    path = METADATA_DIR / f"{dashboard_id}.json"
    if not path.exists():
        return None
    with open(path, "r") as f:
        return json.load(f)


def compute_freshness(metadata, cadence):
    if not metadata or "last_refreshed" not in metadata:
        return "unknown", "N/A", None

    last_refreshed = datetime.fromisoformat(metadata["last_refreshed"])
    if last_refreshed.tzinfo is None:
        last_refreshed = last_refreshed.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    age = now - last_refreshed
    age_seconds = age.total_seconds()

    cadence_seconds = CADENCE_SECONDS.get(cadence, 86400)
    ratio = age_seconds / cadence_seconds

    if ratio < 1.0:
        status = "fresh"
    elif ratio <= 1.8:
        status = "watch"
    else:
        status = "stale"

    age_str = format_age(age_seconds)
    return status, age_str, metadata.get("last_refreshed")


def format_age(seconds):
    if seconds < 60:
        return "JUST NOW"
    if seconds < 3600:
        m = int(seconds // 60)
        return f"{m}MIN AGO"
    if seconds < 86400:
        h = int(seconds // 3600)
        return f"{h}HR AGO"
    days = int(seconds // 86400)
    return f"{days}D AGO"


def get_recently_published(config):
    all_dashboards = []
    for section in config["sections"]:
        for dash in section["dashboards"]:
            meta = load_metadata(dash["id"])
            published = None
            if meta and "last_published_at" in meta:
                published = meta["last_published_at"]
            all_dashboards.append({**dash, "section": section, "last_published_at": published})

    with_dates = [d for d in all_dashboards if d["last_published_at"]]
    with_dates.sort(key=lambda d: d["last_published_at"], reverse=True)
    return with_dates[:4]


def render_status_pip(status):
    classes = {
        "fresh": "pip pip-fresh",
        "watch": "pip pip-watch",
        "stale": "pip pip-stale",
        "unknown": "pip pip-unknown",
    }
    return f'<span class="{classes.get(status, "pip pip-unknown")}"></span>'


def render_ribbon(ribbon):
    if not ribbon:
        return ""
    cls = ribbon.lower()
    return f'<span class="ribbon ribbon-{cls}">{ribbon}</span>'


def render_card(dash, section_id):
    meta = load_metadata(dash["id"])
    status, age_str, _ = compute_freshness(meta, dash.get("cadence", "daily"))
    featured = dash.get("featured", False)
    ribbon = dash.get("ribbon", "")

    card_class = "card card-featured" if featured else "card"
    pip_html = render_status_pip(status)
    ribbon_html = render_ribbon(ribbon)
    tags = []
    if dash.get("cadence"):
        tags.append(dash["cadence"].upper())
    if dash.get("audience"):
        tags.append(dash["audience"].upper())

    tags_html = "".join(f'<span class="tag">{t}</span>' for t in tags)

    return f"""
    <a href="{dash['url']}" class="{card_class}" data-title="{dash['title'].lower()}" data-description="{dash['description'].lower()}" data-section="{section_id}">
      <div class="card-header">
        {ribbon_html}
        <div class="card-status">{pip_html}<span class="age">{age_str}</span></div>
      </div>
      <h3 class="card-title">{dash['title']}</h3>
      <p class="card-desc">{dash['description']}</p>
      <div class="card-footer">
        <div class="card-tags">{tags_html}</div>
        <span class="card-owner">{dash['owner']}</span>
      </div>
    </a>"""


def render_section(section):
    count = len(section["dashboards"])
    cards = "\n".join(render_card(d, section["id"]) for d in section["dashboards"])

    return f"""
  <section class="taxonomy-section" data-section="{section['id']}" id="section-{section['id']}">
    <div class="section-header">
      <div class="section-meta">
        <span class="section-number">§{section['id']}</span>
        <span class="section-icon">{section['icon']}</span>
        <h2 class="section-title">{section['name']}</h2>
      </div>
      <div class="section-info">
        <span class="section-blurb"><em>{section['blurb']}</em></span>
        <span class="section-count">{count} dashboards</span>
        <span class="section-audience">{section['audience']}</span>
      </div>
    </div>
    <div class="card-grid">
      {cards}
    </div>
  </section>"""


def render_recently_published(config):
    recent = get_recently_published(config)
    if not recent:
        recent_items = []
        for section in config["sections"]:
            for dash in section["dashboards"]:
                recent_items.append({**dash, "section": section})
                if len(recent_items) >= 4:
                    break
            if len(recent_items) >= 4:
                break
        recent = recent_items

    items_html = ""
    for item in recent[:4]:
        meta = load_metadata(item["id"])
        status, age_str, _ = compute_freshness(meta, item.get("cadence", "daily"))
        pip = render_status_pip(status)
        section = item.get("section", {})
        items_html += f"""
      <a href="{item['url']}" class="recent-item">
        <div class="recent-status">{pip}<span class="age">{age_str}</span></div>
        <h4 class="recent-title">{item['title']}</h4>
        <span class="recent-section">{section.get('icon', '')} {section.get('name', '')}</span>
      </a>"""

    return f"""
  <section class="recently-published">
    <div class="strip-label">Recently Published</div>
    <div class="recent-grid">
      {items_html}
    </div>
  </section>"""


def render_agent_input(config):
    chips = config.get("agent_chips", [])
    chips_html = "".join(
        f'<button class="chip" data-query="{c}">{c}</button>' for c in chips
    )

    return f"""
  <section class="agent-input-card">
    <div class="agent-glow"></div>
    <div class="agent-header">
      <span class="agent-dot"></span>
      <span class="agent-label">DoseDaily Agent</span>
      <span class="agent-status">Online</span>
    </div>
    <p class="agent-subtitle">Ask a plain-English question about your data. No dashboard required.</p>
    <div class="agent-form">
      <input type="text" id="agent-input" class="agent-field" placeholder="e.g. Why did W19 miss target?" autocomplete="off" />
      <button id="agent-send" class="agent-send" aria-label="Send">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 10L17 3L10 17L9 11L3 10Z" fill="currentColor"/></svg>
      </button>
    </div>
    <div class="agent-chips">{chips_html}</div>
    <div id="agent-response" class="agent-response" style="display:none;"></div>
  </section>"""


def get_current_week_date():
    now = datetime.now()
    week_num = now.isocalendar()[1]
    return f"W{week_num}", now.strftime("%B %d, %Y")


def render_html(config):
    week, date_str = get_current_week_date()
    sections_html = "\n".join(render_section(s) for s in config["sections"])
    recent_html = render_recently_published(config)
    agent_html = render_agent_input(config)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dose HQ — DoseDaily Analytics & Reporting</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,400;9..144,600;9..144,700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
{get_css()}
</style>
</head>
<body>

<header class="masthead">
  <div class="masthead-brand">
    <h1 class="wordmark">Dose HQ</h1>
    <span class="subtitle">DoseDaily Analytics & Reporting</span>
  </div>
  <div class="masthead-meta">
    <div class="meta-block">
      <span class="meta-label">Week</span>
      <span class="meta-value">{week}</span>
    </div>
    <div class="meta-block">
      <span class="meta-label">Date</span>
      <span class="meta-value">{date_str}</span>
    </div>
    <div class="user-block">
      <span class="user-avatar">CM</span>
      <span class="user-name">Chris McMullen</span>
    </div>
  </div>
</header>

<main class="container">
  {agent_html}

  <div class="search-bar">
    <svg class="search-icon" width="18" height="18" viewBox="0 0 18 18" fill="none"><circle cx="7.5" cy="7.5" r="5.5" stroke="currentColor" stroke-width="1.5"/><path d="M12 12L16 16" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
    <input type="text" id="search-input" class="search-field" placeholder="Filter dashboards…" autocomplete="off" />
    <kbd class="search-kbd">⌘K</kbd>
  </div>

  {recent_html}

  {sections_html}

</main>

<footer class="footer">
  <div class="footer-content">
    <span class="footer-credits">Dose HQ · DoseDaily Data Team · Built with Datacore</span>
    <div class="footer-legend">
      <span class="legend-item"><span class="pip pip-fresh"></span> Fresh</span>
      <span class="legend-item"><span class="pip pip-watch"></span> Watch</span>
      <span class="legend-item"><span class="pip pip-stale"></span> Stale</span>
    </div>
  </div>
</footer>

<script>
{get_js()}
</script>

</body>
</html>"""


def get_css():
    return """
:root {
  /* Dose V1 Palette — forest greens + terra cotta on white */
  --ink: #1B3A2A;
  --ink-light: #2E5940;
  --ink-muted: #5A7D6A;
  --ink-soft: #8BA89A;
  --accent: #C45A3C;
  --accent-hover: #D97757;
  --green: #5A8A4A;
  --green-glow: rgba(90, 138, 74, 0.35);
  --amber: #D4944C;
  --amber-glow: rgba(212, 148, 76, 0.35);
  --red: #C45A3C;
  --red-glow: rgba(196, 90, 60, 0.4);
  --bg: #FFFFFF;
  --card-bg: #F8FBF9;
  --card-hover: #F0F5F1;
  --border: #D3E3D8;
  --rule: #D3E3D8;
  --soft: #B0CDB8;
  --cream: #F0F5F1;
  --card-shadow: 0 1px 3px rgba(27,58,42,0.06), 0 1px 2px rgba(27,58,42,0.04);
  --card-shadow-hover: 0 4px 12px rgba(27,58,42,0.1), 0 2px 4px rgba(27,58,42,0.06);
  --radius: 8px;
  --font-serif: 'Fraunces', Georgia, serif;
  --font-mono: 'JetBrains Mono', 'SF Mono', monospace;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: var(--font-serif);
  background: var(--bg);
  color: var(--ink);
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}

/* ── Masthead ── */
.masthead {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 48px;
  border-top: 4px solid var(--ink);
  border-bottom: 1px solid var(--ink);
  background: var(--bg);
  position: sticky;
  top: 0;
  z-index: 100;
}

.wordmark {
  font-family: var(--font-serif);
  font-size: 1.75rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--ink);
}

.subtitle {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--ink-muted);
  letter-spacing: 0.05em;
  text-transform: uppercase;
  margin-top: 2px;
}

.masthead-meta {
  display: flex;
  align-items: center;
  gap: 24px;
}

.meta-block {
  text-align: right;
}

.meta-label {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.6rem;
  color: var(--ink-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.meta-value {
  font-family: var(--font-mono);
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--ink);
}

.user-block {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 24px;
  border-left: 1px solid var(--border);
}

.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--ink);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
}

.user-name {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--ink-light);
}

/* ── Container ── */
.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 32px 48px 64px;
}

/* ── Agent Input Card ── */
.agent-input-card {
  position: relative;
  background: var(--ink);
  color: #fff;
  border-radius: var(--radius);
  padding: 32px;
  margin-bottom: 32px;
  overflow: hidden;
}

.agent-glow {
  position: absolute;
  top: -60px;
  right: -60px;
  width: 200px;
  height: 200px;
  background: radial-gradient(circle, rgba(196, 90, 60, 0.18) 0%, transparent 70%);
  pointer-events: none;
}

.agent-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.agent-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 8px var(--green-glow);
  animation: pulse-dot 2s ease-in-out infinite;
}

@keyframes pulse-dot {
  0%, 100% { opacity: 1; box-shadow: 0 0 8px var(--green-glow); }
  50% { opacity: 0.7; box-shadow: 0 0 16px var(--green-glow); }
}

.agent-label {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #fff;
  opacity: 0.7;
}

.agent-status {
  font-family: var(--font-mono);
  font-size: 0.6rem;
  color: var(--green);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.agent-subtitle {
  font-family: var(--font-serif);
  font-size: 0.95rem;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 20px;
  font-weight: 300;
}

.agent-form {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}

.agent-field {
  flex: 1;
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.15);
  border-radius: 6px;
  padding: 12px 16px;
  font-family: var(--font-serif);
  font-size: 0.95rem;
  color: #fff;
  outline: none;
  transition: border-color 0.2s;
}

.agent-field::placeholder { color: rgba(255, 255, 255, 0.4); }
.agent-field:focus { border-color: rgba(255,255,255,0.35); }

.agent-send {
  background: var(--accent);
  border: none;
  border-radius: 6px;
  padding: 12px 16px;
  color: white;
  cursor: pointer;
  transition: background 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.agent-send:hover { background: var(--accent-hover); }

.agent-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.chip {
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.12);
  border-radius: 20px;
  padding: 6px 14px;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: rgba(255, 255, 255, 0.65);
  cursor: pointer;
  transition: all 0.2s;
}

.chip:hover {
  background: rgba(255,255,255,0.12);
  color: #fff;
  border-color: rgba(255,255,255,0.25);
}

.agent-response {
  margin-top: 20px;
  padding: 16px;
  background: rgba(255,255,255,0.05);
  border-radius: 6px;
  border: 1px solid rgba(255,255,255,0.1);
}

.agent-thinking {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.5);
  animation: thinking-blink 1.5s ease-in-out infinite;
}

@keyframes thinking-blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.agent-message {
  font-family: var(--font-serif);
  font-size: 0.9rem;
  color: rgba(255, 255, 255, 0.85);
  line-height: 1.6;
}

/* ── Search Bar ── */
.search-bar {
  position: relative;
  margin-bottom: 32px;
}

.search-icon {
  position: absolute;
  left: 16px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--ink-muted);
}

.search-field {
  width: 100%;
  padding: 14px 16px 14px 44px;
  font-family: var(--font-serif);
  font-size: 0.95rem;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--ink);
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.search-field:focus {
  border-color: var(--ink-muted);
  box-shadow: 0 0 0 3px rgba(27, 58, 42, 0.08);
}

.search-field::placeholder { color: var(--ink-muted); }

.search-kbd {
  position: absolute;
  right: 14px;
  top: 50%;
  transform: translateY(-50%);
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--ink-muted);
  background: var(--cream);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 2px 8px;
}

/* ── Recently Published ── */
.recently-published {
  position: relative;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 28px 24px 24px;
  margin-bottom: 40px;
  background: var(--card-bg);
}

.strip-label {
  position: absolute;
  top: -10px;
  left: 24px;
  background: var(--bg);
  padding: 0 12px;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--ink-muted);
}

.recent-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.recent-item {
  padding: 12px;
  border-radius: 6px;
  text-decoration: none;
  color: var(--ink);
  transition: background 0.2s;
}

.recent-item:hover { background: var(--cream); }

.recent-status {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.recent-title {
  font-family: var(--font-serif);
  font-size: 0.85rem;
  font-weight: 600;
  margin-bottom: 4px;
  line-height: 1.3;
}

.recent-section {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--ink-muted);
}

/* ── Age label ── */
.age {
  font-family: var(--font-mono);
  font-size: 0.6rem;
  color: var(--ink-muted);
  letter-spacing: 0.05em;
}

/* ── Status Pips ── */
.pip {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.pip-fresh {
  background: var(--green);
  box-shadow: 0 0 6px var(--green-glow);
}

.pip-watch {
  background: var(--amber);
  box-shadow: 0 0 6px var(--amber-glow);
}

.pip-stale {
  background: var(--red);
  box-shadow: 0 0 6px var(--red-glow);
  animation: pulse-stale 1.5s ease-in-out infinite;
}

.pip-unknown {
  background: var(--ink-muted);
  opacity: 0.4;
}

@keyframes pulse-stale {
  0%, 100% { opacity: 1; box-shadow: 0 0 6px var(--red-glow); }
  50% { opacity: 0.6; box-shadow: 0 0 14px var(--red-glow); }
}

/* ── Taxonomy Sections ── */
.taxonomy-section {
  margin-bottom: 48px;
}

.taxonomy-section.hidden { display: none; }

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 2px solid var(--ink);
}

.section-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

.section-number {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--ink-muted);
  letter-spacing: 0.05em;
}

.section-icon { font-size: 1.3rem; }

.section-title {
  font-family: var(--font-serif);
  font-size: 1.25rem;
  font-weight: 600;
}

.section-info {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

.section-blurb {
  font-family: var(--font-serif);
  font-size: 0.8rem;
  color: var(--ink-muted);
  font-style: italic;
  max-width: 400px;
  text-align: right;
}

.section-count {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--ink-muted);
  letter-spacing: 0.05em;
}

.section-audience {
  font-family: var(--font-mono);
  font-size: 0.6rem;
  color: var(--ink-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

/* ── Card Grid ── */
.card-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

/* ── Cards ── */
.card {
  display: flex;
  flex-direction: column;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 20px;
  text-decoration: none;
  color: var(--ink);
  transition: box-shadow 0.2s, transform 0.15s;
  position: relative;
}

.card:hover {
  box-shadow: var(--card-shadow-hover);
  transform: translateY(-1px);
}

.card.hidden { display: none; }

.card-featured {
  background: var(--ink);
  color: #fff;
  border-color: var(--ink);
}

.card-featured .card-desc { color: rgba(255, 255, 255, 0.65); }
.card-featured .card-owner { color: rgba(255, 255, 255, 0.5); }
.card-featured .tag { background: rgba(255,255,255,0.1); color: rgba(255,255,255,0.7); border-color: rgba(255,255,255,0.15); }
.card-featured .age { color: rgba(255, 255, 255, 0.5); }

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.card-status {
  display: flex;
  align-items: center;
  gap: 6px;
}

.card-title {
  font-family: var(--font-serif);
  font-size: 0.95rem;
  font-weight: 600;
  margin-bottom: 8px;
  line-height: 1.3;
}

.card-desc {
  font-family: var(--font-serif);
  font-size: 0.8rem;
  color: var(--ink-light);
  line-height: 1.5;
  flex: 1;
  margin-bottom: 16px;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-tags {
  display: flex;
  gap: 6px;
}

.tag {
  font-family: var(--font-mono);
  font-size: 0.55rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  padding: 2px 8px;
  border: 1px solid var(--border);
  border-radius: 3px;
  color: var(--ink-muted);
}

.card-owner {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--ink-muted);
}

/* ── Ribbons ── */
.ribbon {
  font-family: var(--font-mono);
  font-size: 0.55rem;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  padding: 2px 10px;
  border-radius: 3px;
  font-weight: 600;
}

.ribbon-flagship { background: var(--accent); color: white; }
.ribbon-dev { background: var(--amber); color: var(--ink); }
.ribbon-new { background: var(--green); color: white; }
.ribbon-wip { background: var(--border); color: var(--ink-muted); }

/* ── Footer ── */
.footer {
  border-top: 1px solid var(--border);
  padding: 24px 48px;
  background: var(--bg);
}

.footer-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  max-width: 1200px;
  margin: 0 auto;
}

.footer-credits {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--ink-muted);
}

.footer-legend {
  display: flex;
  gap: 16px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  color: var(--ink-muted);
}

/* ── Responsive ── */
@media (max-width: 1100px) {
  .card-grid { grid-template-columns: repeat(2, 1fr); }
  .recent-grid { grid-template-columns: repeat(2, 1fr); }
  .masthead { padding: 16px 24px; }
  .container { padding: 24px; }
}

@media (max-width: 720px) {
  .card-grid { grid-template-columns: 1fr; }
  .recent-grid { grid-template-columns: 1fr; }
  .masthead { flex-direction: column; gap: 12px; align-items: flex-start; }
  .masthead-meta { flex-wrap: wrap; gap: 12px; }
  .section-header { flex-direction: column; gap: 8px; }
  .section-info { align-items: flex-start; }
  .section-blurb { text-align: left; }
  .agent-chips { flex-direction: column; }
  .footer-content { flex-direction: column; gap: 12px; }
}
"""


def get_js():
    return """
// ── Search Filter ──
const searchInput = document.getElementById('search-input');
const sections = document.querySelectorAll('.taxonomy-section');
const cards = document.querySelectorAll('.card');

function filterDashboards(query) {
  const q = query.toLowerCase().trim();

  cards.forEach(card => {
    if (!q) {
      card.classList.remove('hidden');
      return;
    }
    const title = card.dataset.title || '';
    const desc = card.dataset.description || '';
    const match = title.includes(q) || desc.includes(q);
    card.classList.toggle('hidden', !match);
  });

  sections.forEach(section => {
    const visibleCards = section.querySelectorAll('.card:not(.hidden)');
    section.classList.toggle('hidden', visibleCards.length === 0 && q.length > 0);
  });
}

searchInput.addEventListener('input', (e) => filterDashboards(e.target.value));

// ── ⌘+K Shortcut ──
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
    e.preventDefault();
    searchInput.focus();
    searchInput.select();
  }
});

// ── Chip Handlers ──
document.querySelectorAll('.chip').forEach(chip => {
  chip.addEventListener('click', () => {
    const agentInput = document.getElementById('agent-input');
    agentInput.value = chip.dataset.query;
    agentInput.focus();
  });
});

// ── Agent Input ──
const agentSend = document.getElementById('agent-send');
const agentInput = document.getElementById('agent-input');
const agentResponse = document.getElementById('agent-response');
let sessionHistory = [];

async function sendAgentQuery() {
  const query = agentInput.value.trim();
  if (!query) return;

  sessionHistory.push({ role: 'user', content: query });

  agentResponse.style.display = 'block';
  agentResponse.innerHTML = '<div class="agent-thinking">Thinking…</div>';

  try {
    const res = await fetch('/api/agent/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, history: sessionHistory }),
    });

    if (!res.ok) throw new Error('Agent unavailable');
    const data = await res.json();
    sessionHistory.push({ role: 'assistant', content: data.answer });
    renderAgentHistory();
  } catch (err) {
    // Stub fallback for v1
    const stubAnswer = "This feature is coming soon. In the meantime, try one of these dashboards:";
    sessionHistory.push({ role: 'assistant', content: stubAnswer, stub: true });
    renderAgentHistory();
  }
}

function renderAgentHistory() {
  let html = '';
  sessionHistory.forEach((msg, i) => {
    if (msg.role === 'user') {
      html += '<div class="agent-message" style="opacity:0.5;margin-bottom:8px;">▸ ' + escapeHtml(msg.content) + '</div>';
    } else {
      html += '<div class="agent-message" style="margin-bottom:12px;">' + escapeHtml(msg.content);
      if (msg.stub) {
        html += '<div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;">';
        html += '<a href="/wbr" class="chip" style="text-decoration:none;">Omnichannel Executive Summary</a>';
        html += '<a href="/dashboards/refill-rate-retention-subscriptions" class="chip" style="text-decoration:none;">Retention & Subscriptions</a>';
        html += '<a href="/dashboards/purity-test" class="chip" style="text-decoration:none;">The Purity Test</a>';
        html += '</div>';
      }
      html += '</div>';
    }
  });
  agentResponse.innerHTML = html;
}

function escapeHtml(text) {
  const d = document.createElement('div');
  d.textContent = text;
  return d.innerHTML;
}

agentSend.addEventListener('click', sendAgentQuery);
agentInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    e.preventDefault();
    sendAgentQuery();
  }
});
"""


def main():
    config = load_config()

    total_dashboards = sum(len(s["dashboards"]) for s in config["sections"])
    print(f"Loaded {total_dashboards} dashboards across {len(config['sections'])} sections")

    os.makedirs(METADATA_DIR, exist_ok=True)

    html = render_html(config)
    with open(OUTPUT_PATH, "w") as f:
        f.write(html)

    print(f"Homepage rendered → {OUTPUT_PATH}")
    print(f"Metadata directory → {METADATA_DIR}/")


if __name__ == "__main__":
    main()
