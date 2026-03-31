#!/usr/bin/env python3
"""
format-actions.py — Format optimization recommendations into actionable YAML.

Reads:
  --plan: YAML file with optimization recommendations
  --policies: YAML file with resource policies
  --output: Output path for action items YAML
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

try:
    import yaml
except ImportError:
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "pyyaml", "-q"], check=True)
    import yaml


RISK_LEVELS = {
    "terminate": {
        "production": "HIGH",
        "staging": "MEDIUM",
        "development": "LOW",
        "unknown": "MEDIUM",
    },
    "right-size": {
        "production": "MEDIUM",
        "staging": "LOW",
        "development": "LOW",
        "unknown": "LOW",
    },
    "reserve": {
        "production": "LOW",
        "staging": "LOW",
        "development": "LOW",
        "unknown": "LOW",
    },
}


def get_environment(tags: dict) -> str:
    env = tags.get("environment", tags.get("env", "unknown"))
    if env in ("prod", "production"):
        return "production"
    if env in ("stage", "staging"):
        return "staging"
    if env in ("dev", "development"):
        return "development"
    return "unknown"


def format_action(rec: dict, policies: dict) -> dict:
    resource_type = rec.get("resource_type", "ec2")
    tags = rec.get("tags", {})
    env = get_environment(tags)
    action = rec.get("recommended_action", "investigate")
    risk = RISK_LEVELS.get(action, {}).get(env, "MEDIUM")

    # Check if protected
    type_policy = policies.get("policies", {}).get(resource_type, {})
    protected_tags = type_policy.get("protected_tags", [])
    is_protected = any(
        str(v).lower() in protected_tags
        for v in tags.values()
    )
    if is_protected:
        action = "skip"
        risk = "PROTECTED"

    return {
        "resource_id": rec.get("resource_id"),
        "resource_type": resource_type,
        "current_config": rec.get("current_config", rec.get("instance_type")),
        "recommended_config": rec.get("recommended_config"),
        "recommended_action": action,
        "estimated_monthly_savings": rec.get("potential_monthly_savings", 0.0),
        "confidence": rec.get("confidence", "MEDIUM"),
        "risk_level": risk,
        "tags": tags,
        "environment": env,
        "notes": rec.get("notes", ""),
        "generated_date": date.today().isoformat(),
    }


def main():
    parser = argparse.ArgumentParser(description="Format optimization plan into action items")
    parser.add_argument("--plan", required=True, help="Path to optimization plan YAML/JSON")
    parser.add_argument("--policies", required=True, help="Path to resource policies YAML")
    parser.add_argument("--output", required=True, help="Output path for action items YAML")
    args = parser.parse_args()

    # Load plan (support both YAML and JSON)
    plan_path = Path(args.plan)
    if not plan_path.exists():
        print(f"Warning: plan file {args.plan} not found, creating empty action list", file=sys.stderr)
        recommendations = []
    else:
        with open(plan_path) as f:
            content = f.read()
        try:
            plan = yaml.safe_load(content)
            recommendations = plan.get("recommendations", [])
        except Exception:
            recommendations = []

    with open(args.policies) as f:
        policies = yaml.safe_load(f)

    actions = [format_action(r, policies) for r in recommendations if r]

    # Sort by savings descending
    actions.sort(key=lambda a: a.get("estimated_monthly_savings", 0), reverse=True)

    output = {
        "generated_date": date.today().isoformat(),
        "total_actions": len(actions),
        "total_estimated_monthly_savings": round(
            sum(a.get("estimated_monthly_savings", 0) for a in actions if a.get("recommended_action") != "skip"),
            2
        ),
        "actions": actions,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        yaml.dump(output, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

    actionable = [a for a in actions if a.get("recommended_action") not in ("skip", "investigate")]
    print(f"Formatted {len(actionable)} actionable items → {args.output}")
    print(f"Total estimated monthly savings: ${output['total_estimated_monthly_savings']:.2f}")


if __name__ == "__main__":
    main()
