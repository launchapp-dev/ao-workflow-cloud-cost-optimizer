#!/usr/bin/env python3
"""
collect-ri-data.py — Parse reserved instance utilization and compute coverage gaps.

Reads:
  --ri-portfolio: JSON file with RI portfolio data
  --inventory: JSON file with current resource inventory (on-demand instances)
  --thresholds: YAML file with RI thresholds
  --output: Output path for RI analysis input JSON
"""
import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "pyyaml", "-q"], check=True)
    import yaml


def parse_date(d: str) -> date:
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(d, fmt).date()
        except ValueError:
            continue
    return date.today()


def main():
    parser = argparse.ArgumentParser(description="Collect and analyze RI portfolio data")
    parser.add_argument("--ri-portfolio", required=True, help="Path to RI portfolio JSON")
    parser.add_argument("--inventory", required=True, help="Path to current inventory JSON")
    parser.add_argument("--thresholds", required=True, help="Path to thresholds YAML")
    parser.add_argument("--output", required=True, help="Output path for RI analysis JSON")
    args = parser.parse_args()

    with open(args.ri_portfolio) as f:
        portfolio = json.load(f)

    with open(args.thresholds) as f:
        thresholds = yaml.safe_load(f)

    # Load inventory (may be sample or current)
    inventory_path = Path(args.inventory)
    if inventory_path.exists():
        with open(inventory_path) as f:
            inventory = json.load(f)
        resources = inventory.get("resources", [])
    else:
        resources = []

    today = date.today()
    expiry_warning_days = thresholds.get("ri", {}).get("expiry_warning_days", 90)
    coverage_target = thresholds.get("ri", {}).get("coverage_target_pct", 80)

    reserved_instances = portfolio.get("reserved_instances", [])
    on_demand_summary = portfolio.get("on_demand_summary", {})

    # Process RIs
    ri_analysis = []
    for ri in reserved_instances:
        end_date = parse_date(ri["end"])
        days_to_expiry = (end_date - today).days
        expiring_soon = days_to_expiry <= expiry_warning_days and days_to_expiry > 0
        expired = days_to_expiry <= 0

        ri_analysis.append({
            "ri_id": ri["ri_id"],
            "instance_type": ri["instance_type"],
            "instance_family": ri["instance_type"].split(".")[0],
            "quantity": ri["quantity"],
            "state": ri["state"],
            "end_date": ri["end"],
            "days_to_expiry": days_to_expiry,
            "expiring_soon": expiring_soon,
            "expired": expired,
            "utilization_pct": ri["utilization_pct"],
            "hourly_rate": ri["hourly_rate"],
            "monthly_cost": round(ri["hourly_rate"] * ri["quantity"] * 730, 2),
            "is_wasted": ri["utilization_pct"] < 50,
            "coverage_note": ri.get("coverage_note", ""),
            "term": ri.get("term"),
            "offering_type": ri.get("offering_type"),
        })

    # Compute coverage by instance family
    family_coverage = {}
    for key, count in on_demand_summary.items():
        if "_running" in key:
            family_key = key.replace("_running", "")
            family_clean = family_key.replace("_", ".").replace("..", "_")
            covered_key = key.replace("_running", "_ri_covered")
            covered = on_demand_summary.get(covered_key, 0)
            coverage_pct = (covered / count * 100) if count > 0 else 100
            family_coverage[family_clean] = {
                "running": count,
                "ri_covered": covered,
                "on_demand": count - covered,
                "coverage_pct": round(coverage_pct, 1),
                "gap": coverage_pct < coverage_target,
            }

    # Overall RI coverage
    total_running = sum(v.get("running", 0) for k, v in family_coverage.items()
                        if isinstance(v, dict))
    total_covered = sum(v.get("ri_covered", 0) for k, v in family_coverage.items()
                        if isinstance(v, dict))
    overall_coverage_pct = (total_covered / total_running * 100) if total_running > 0 else 0

    output = {
        "analysis_date": today.isoformat(),
        "overall_ri_coverage_pct": round(overall_coverage_pct, 1),
        "coverage_target_pct": coverage_target,
        "coverage_gap": coverage_target - overall_coverage_pct,
        "ri_count": len(reserved_instances),
        "expiring_soon_count": sum(1 for ri in ri_analysis if ri["expiring_soon"]),
        "wasted_ri_count": sum(1 for ri in ri_analysis if ri["is_wasted"]),
        "reserved_instances": ri_analysis,
        "family_coverage": family_coverage,
        "on_demand_summary": on_demand_summary,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    print(f"RI analysis: {overall_coverage_pct:.1f}% coverage (target: {coverage_target}%)")
    wasted = [ri for ri in ri_analysis if ri["is_wasted"]]
    expiring = [ri for ri in ri_analysis if ri["expiring_soon"]]
    print(f"  Wasted RIs: {len(wasted)}, Expiring soon: {len(expiring)}")
    print(f"Output → {args.output}")


if __name__ == "__main__":
    main()
