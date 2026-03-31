#!/usr/bin/env python3
"""
aggregate-weekly.py — Aggregate daily scan results for the past 7 days.

Reads:
  --reports-dir: Directory containing daily reports (reports/daily/)
  --history: Path to savings history JSON
  --output: Output path for weekly aggregate JSON
"""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

try:
    import yaml
except ImportError:
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "pyyaml", "-q"], check=True)
    import yaml


def main():
    parser = argparse.ArgumentParser(description="Aggregate daily results for weekly report")
    parser.add_argument("--reports-dir", required=True, help="Directory with daily reports")
    parser.add_argument("--history", required=True, help="Path to savings history JSON")
    parser.add_argument("--output", required=True, help="Output path for aggregate JSON")
    args = parser.parse_args()

    # Load savings history for the past 7 days
    history_path = Path(args.history)
    if not history_path.exists():
        print("No savings history found, creating minimal aggregate", file=sys.stderr)
        history_entries = []
    else:
        with open(history_path) as f:
            history_data = json.load(f)
        history_entries = history_data.get("history", [])

    today = date.today()
    week_start = today - timedelta(days=6)
    week_entries = [
        e for e in history_entries
        if week_start.isoformat() <= e["date"] <= today.isoformat()
    ]

    if not week_entries:
        print("No history entries for the past 7 days", file=sys.stderr)
        week_entries = []

    # Compute weekly aggregates
    total_waste = sum(e.get("identified_waste_monthly", 0) for e in week_entries)
    avg_waste = total_waste / len(week_entries) if week_entries else 0
    max_waste = max((e.get("identified_waste_monthly", 0) for e in week_entries), default=0)
    total_orphans = sum(e.get("orphan_count", 0) for e in week_entries)
    avg_orphans = total_orphans / len(week_entries) if week_entries else 0
    anomaly_days = [e for e in week_entries if e.get("anomaly_flag")]

    # Previous week for trend
    prev_week_entries = [
        e for e in history_entries
        if (week_start - timedelta(days=7)).isoformat() <= e["date"] < week_start.isoformat()
    ]
    prev_avg_waste = (
        sum(e.get("identified_waste_monthly", 0) for e in prev_week_entries) / len(prev_week_entries)
        if prev_week_entries else None
    )

    week_over_week_change_pct = None
    if prev_avg_waste and prev_avg_waste > 0:
        week_over_week_change_pct = round(
            ((avg_waste - prev_avg_waste) / prev_avg_waste) * 100, 1
        )

    # Count daily reports
    reports_dir = Path(args.reports_dir)
    daily_report_count = len(list(reports_dir.glob("*.md"))) if reports_dir.exists() else 0

    output = {
        "week_start": week_start.isoformat(),
        "week_end": today.isoformat(),
        "generated_at": today.isoformat(),
        "days_with_data": len(week_entries),
        "daily_report_count": daily_report_count,
        "weekly_totals": {
            "total_identified_waste_monthly": round(total_waste, 2),
            "avg_daily_identified_waste_monthly": round(avg_waste, 2),
            "max_single_day_waste_monthly": round(max_waste, 2),
            "total_orphan_detections": total_orphans,
            "avg_daily_orphan_count": round(avg_orphans, 1),
            "anomaly_days": len(anomaly_days),
        },
        "trends": {
            "week_over_week_change_pct": week_over_week_change_pct,
            "direction": (
                "improving" if week_over_week_change_pct and week_over_week_change_pct < 0
                else "worsening" if week_over_week_change_pct and week_over_week_change_pct > 5
                else "stable"
            ),
        },
        "daily_breakdown": week_entries,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Weekly aggregate: avg waste ${avg_waste:.2f}/mo, {len(week_entries)} days → {args.output}")
    if week_over_week_change_pct is not None:
        direction = "↑" if week_over_week_change_pct > 0 else "↓"
        print(f"Week-over-week: {direction}{abs(week_over_week_change_pct):.1f}%")


if __name__ == "__main__":
    main()
