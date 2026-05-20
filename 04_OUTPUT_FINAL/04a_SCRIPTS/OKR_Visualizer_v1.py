"""
OKR Visualizer v1 — Data Transformation & HTML Renderer
Reads OKR Tracker.xlsx (two sheets), normalizes into long-form,
and renders the OKR dashboard HTML.

Data Transformation Logic (Technical Appendix):
1. Sheet "OKR Tracker" → wide-form bi-weekly commentary
   - Rows 4-12 contain objectives with Function, Objective, Lead, Key Results, Status
   - Columns G-Z alternate "Last 2 weeks" / "Next 2 weeks" per bi-weekly period
   - Date headers start at G1 (2026-02-16) and increment by 14 days
   - We walk right-to-left to find the latest non-empty commentary pair

2. Sheet "wip - performance summary" → quantitative KR targets
   - Three header groups: "Healthy Aging Platform" (row 5), "Customer Journey" (row 29),
     "Channel Expansion" (row 35)
   - Each group has: Function, Objective, Owner, Key Result, Type, Target, Current Value, Status
   - Target and Current Value are mostly "N/A" (pending BigQuery integration)

3. Mapping between sheets:
   - Join on Function + Objective text (fuzzy match on objective substring)
   - OKR Tracker provides status + narrative; performance summary provides KR breakdown

4. Status mapping:
   - "On Track" → green pip (var(--green))
   - "Behind"   → amber pip (var(--amber))
   - "At Risk"  → red pip with pulse animation (var(--red))
"""

import openpyxl
import json
from datetime import datetime, timedelta
from pathlib import Path


def extract_okr_tracker(wb):
    ws = wb["OKR Tracker"]
    objectives = []

    base_date = datetime(2026, 2, 16)
    periods = []
    for i in range(10):
        col = 7 + (i * 2)
        period_start = base_date + timedelta(days=14 * i)
        periods.append({
            "col_last": col,
            "col_next": col + 1,
            "week_of": period_start.strftime("%Y-%m-%d"),
        })

    for row_num in range(4, 13):
        platform = ws.cell(row=row_num, column=1).value
        function = ws.cell(row=row_num, column=2).value
        objective = ws.cell(row=row_num, column=3).value
        lead = ws.cell(row=row_num, column=4).value
        key_results_raw = ws.cell(row=row_num, column=5).value
        status = ws.cell(row=row_num, column=6).value

        if not function and not objective:
            continue

        latest_last2 = None
        latest_next2 = None
        latest_period = None

        for period in reversed(periods):
            last2 = ws.cell(row=row_num, column=period["col_last"]).value
            next2 = ws.cell(row=row_num, column=period["col_next"]).value
            if last2 or next2:
                latest_last2 = last2 or "No update provided this cycle"
                latest_next2 = next2 or ""
                latest_period = period["week_of"]
                break

        commentary_history = []
        for period in periods:
            last2 = ws.cell(row=row_num, column=period["col_last"]).value
            next2 = ws.cell(row=row_num, column=period["col_next"]).value
            if last2 or next2:
                commentary_history.append({
                    "week_of": period["week_of"],
                    "last_2_weeks": last2 or "",
                    "next_2_weeks": next2 or "",
                })

        objectives.append({
            "platform": platform,
            "function": function,
            "objective": objective,
            "lead": lead,
            "key_results_raw": key_results_raw,
            "status": status,
            "latest_period": latest_period,
            "latest_last_2_weeks": latest_last2,
            "latest_next_2_weeks": latest_next2,
            "commentary_history": commentary_history,
        })

    return objectives


def extract_performance_summary(wb):
    ws = wb["wip - performance summary"]
    key_results = []
    current_function = None
    current_objective = None
    current_owner = None

    for row_num in range(7, 50):
        func = ws.cell(row=row_num, column=2).value
        obj = ws.cell(row=row_num, column=3).value
        owner = ws.cell(row=row_num, column=4).value
        kr = ws.cell(row=row_num, column=5).value
        kr_type = ws.cell(row=row_num, column=6).value
        target = ws.cell(row=row_num, column=7).value
        current_val = ws.cell(row=row_num, column=8).value
        status = ws.cell(row=row_num, column=9).value

        if func and func not in ("Function",):
            current_function = func
        if obj and obj not in ("Objective",):
            current_objective = obj
        if owner and owner not in ("Owner",):
            current_owner = owner

        if kr and kr not in ("Key Result",):
            key_results.append({
                "function": current_function,
                "objective": current_objective,
                "owner": current_owner,
                "key_result": kr,
                "type": kr_type,
                "target": target,
                "current_value": current_val,
                "status": status,
            })

    return key_results


def build_long_form_log(objectives):
    """Convert wide-form commentary into long-form historical log."""
    log = []
    for obj in objectives:
        for entry in obj["commentary_history"]:
            log.append({
                "function": obj["function"],
                "objective": obj["objective"],
                "lead": obj["lead"],
                "status": obj["status"],
                "period_start": entry["week_of"],
                "last_2_weeks": entry["last_2_weeks"],
                "next_2_weeks": entry["next_2_weeks"],
            })
    return log


def status_class(status):
    if not status:
        return "behind"
    s = status.lower().strip()
    if s == "on track":
        return "on-track"
    elif s == "behind":
        return "behind"
    elif s == "at risk":
        return "at-risk"
    return "behind"


def summarize(objectives):
    counts = {"on-track": 0, "behind": 0, "at-risk": 0}
    for obj in objectives:
        cls = status_class(obj["status"])
        counts[cls] = counts.get(cls, 0) + 1
    return {
        "total": len(objectives),
        **counts,
    }


def main():
    xlsx_path = Path.home() / "Desktop" / "OKR Tracker.xlsx"
    wb = openpyxl.load_workbook(str(xlsx_path))

    objectives = extract_okr_tracker(wb)
    key_results = extract_performance_summary(wb)
    long_form = build_long_form_log(objectives)
    summary = summarize(objectives)

    print(f"Extracted {len(objectives)} objectives")
    print(f"Extracted {len(key_results)} key results from performance summary")
    print(f"Generated {len(long_form)} long-form log entries")
    print(f"Summary: {summary}")

    output_dir = Path(__file__).parent.parent / "04c_VIZ"
    output_dir.mkdir(parents=True, exist_ok=True)

    data_out = output_dir / "okr_data.json"
    with open(data_out, "w") as f:
        json.dump({
            "extracted_at": datetime.now().isoformat(),
            "summary": summary,
            "objectives": objectives,
            "key_results": key_results,
            "long_form_log": long_form,
        }, f, indent=2, default=str)

    print(f"Data written to {data_out}")


if __name__ == "__main__":
    main()
