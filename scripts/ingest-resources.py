#!/usr/bin/env python3
"""
ingest-resources.py — Parse cloud resource exports and normalize into standard inventory format.

Reads:
  --inventory: JSON file with raw resource inventory
  --utilization: CSV file with utilization metrics
  --pricing: YAML file with per-resource pricing
  --output: Output path for normalized inventory JSON
"""
import argparse
import json
import csv
import sys
from datetime import datetime, date, timezone
from pathlib import Path

try:
    import yaml
except ImportError:
    print("Installing PyYAML...", file=sys.stderr)
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "pyyaml", "-q"], check=True)
    import yaml


def load_pricing(pricing_path: str) -> dict:
    with open(pricing_path) as f:
        return yaml.safe_load(f)


def compute_monthly_cost(resource: dict, pricing: dict) -> float:
    """Compute monthly cost from daily cost or pricing config."""
    if resource.get("daily_cost") is not None:
        return round(resource["daily_cost"] * 30, 2)
    return 0.0


def load_utilization(util_path: str) -> dict:
    """Load utilization CSV into a dict keyed by resource_id."""
    util = {}
    with open(util_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            util[row["resource_id"]] = {
                "avg_cpu_pct": float(row["avg_cpu_pct"]) if row["avg_cpu_pct"] else None,
                "max_cpu_pct": float(row["max_cpu_pct"]) if row["max_cpu_pct"] else None,
                "avg_memory_pct": float(row["avg_memory_pct"]) if row["avg_memory_pct"] else None,
                "avg_network_mbps": float(row["avg_network_mbps"]) if row["avg_network_mbps"] else None,
                "avg_disk_iops": float(row["avg_disk_iops"]) if row["avg_disk_iops"] else None,
                "uptime_pct": float(row["uptime_pct"]) if row["uptime_pct"] else None,
                "period_days": int(row["period_days"]) if row["period_days"] else 14,
            }
    return util


def normalize_resource(resource: dict, utilization: dict, pricing: dict) -> dict:
    """Normalize a raw resource into standard format."""
    resource_id = resource["resource_id"]
    util = utilization.get(resource_id, {})

    return {
        "resource_id": resource_id,
        "resource_type": resource["resource_type"],
        "region": resource.get("region", "us-east-1"),
        "account_id": resource.get("account_id", "unknown"),
        "state": resource.get("state"),
        "instance_type": resource.get("instance_type") or resource.get("volume_type") or resource.get("engine"),
        "tags": resource.get("tags", {}),
        "daily_cost": resource.get("daily_cost", 0.0),
        "monthly_cost": compute_monthly_cost(resource, pricing),
        "utilization": util,
        "raw": resource,
    }


def main():
    parser = argparse.ArgumentParser(description="Ingest and normalize cloud resource data")
    parser.add_argument("--inventory", required=True, help="Path to raw inventory JSON")
    parser.add_argument("--utilization", required=True, help="Path to utilization CSV")
    parser.add_argument("--output", required=True, help="Output path for normalized JSON")
    parser.add_argument("--pricing", required=True, help="Path to pricing YAML")
    args = parser.parse_args()

    pricing = load_pricing(args.pricing)
    utilization = load_utilization(args.utilization)

    with open(args.inventory) as f:
        raw_inventory = json.load(f)

    resources = raw_inventory.get("resources", [])
    normalized = [normalize_resource(r, utilization, pricing) for r in resources]

    total_daily_cost = sum(r["daily_cost"] for r in normalized)
    total_monthly_cost = sum(r["monthly_cost"] for r in normalized)

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scan_date": date.today().isoformat(),
        "account_id": raw_inventory.get("account_id"),
        "region": raw_inventory.get("region"),
        "resource_count": len(normalized),
        "total_daily_cost": round(total_daily_cost, 2),
        "total_monthly_cost": round(total_monthly_cost, 2),
        "resources": normalized,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(f"Normalized {len(normalized)} resources → {args.output}")
    print(f"Total monthly cost: ${total_monthly_cost:.2f}")


if __name__ == "__main__":
    main()
