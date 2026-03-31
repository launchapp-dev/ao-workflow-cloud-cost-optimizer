# Cloud Cost Optimizer — Plan

## Overview

A FinOps pipeline that analyzes cloud resource usage data, identifies waste (idle resources, orphans, oversized instances), recommends optimizations (right-sizing, reserved instances, termination), tracks savings, and produces executive reports. Cloud waste averages 32% of spend — this pipeline directly impacts the bottom line.

## Agents

| Agent | Model | Role |
|---|---|---|
| **resource-scanner** | claude-haiku-4-5 | Ingests cloud resource inventory and usage data, normalizes into standard format |
| **utilization-analyzer** | claude-sonnet-4-6 | Analyzes CPU/memory/network utilization, classifies resources as idle/underutilized/right-sized/overutilized |
| **orphan-detector** | claude-haiku-4-5 | Identifies orphaned resources: unattached volumes, unused elastic IPs, stale snapshots, idle load balancers |
| **optimization-planner** | claude-sonnet-4-6 | Generates right-sizing recommendations, RI/SP purchase suggestions, termination candidates with savings estimates |
| **savings-tracker** | claude-haiku-4-5 | Compares current spend against baseline, tracks implemented savings, updates historical records |
| **report-generator** | claude-sonnet-4-6 | Produces executive dashboards, weekly savings summaries, monthly optimization reviews |

## MCP Servers

| Server | Purpose |
|---|---|
| `filesystem` | Read cloud data exports, write reports/recommendations, maintain savings history |
| `sequential-thinking` | Multi-step analysis for RI coverage optimization and right-sizing decisions |

## Phase Pipeline

### Workflow 1: `daily-optimization-scan` (runs daily at 6am)

1. **ingest-resources** (command) — Run python3 script to parse cloud resource exports (CSV/JSON from data/ directory), normalize into unified inventory format, compute per-resource daily cost
2. **analyze-utilization** (agent: utilization-analyzer) — Read normalized inventory, classify each resource by utilization tier (idle <5%, underutilized <30%, right-sized 30-70%, overutilized >70%), flag idle resources for immediate action
3. **detect-orphans** (agent: orphan-detector) — Scan for orphaned resources: volumes with no attachment, elastic IPs not associated, snapshots older than 90 days with no AMI reference, load balancers with zero targets. Output orphan list with estimated monthly waste
4. **plan-optimizations** (agent: optimization-planner) — Decision phase. For each underutilized/idle resource, recommend action: terminate, right-size, reserve, or investigate. Calculate projected monthly savings. Verdict: `actionable` (clear savings >$100/mo), `investigate` (unclear data, need more metrics), `minimal` (savings <$100/mo, skip)
   - On `investigate` → rework to `analyze-utilization` (max 2 rework attempts)
   - On `actionable` → continue to `generate-actions`
   - On `minimal` → skip to `update-savings-log`
5. **generate-actions** (command) — Run python3 script to format optimization recommendations into actionable YAML (resource ID, current config, recommended config, estimated savings, risk level)
6. **update-savings-log** (agent: savings-tracker) — Compare today's findings against historical baseline in data/savings-history.json. Update cumulative savings tracker. Flag any spend anomalies (>20% increase vs last week)
7. **write-daily-report** (agent: report-generator) — Produce daily optimization report: top savings opportunities, newly detected orphans, savings trend chart data, action items summary

### Workflow 2: `weekly-executive-report` (runs Monday 8am)

1. **aggregate-weekly** (command) — Run python3 script to aggregate daily scan results from the past 7 days, compute weekly totals and trends
2. **write-executive-summary** (agent: report-generator) — Produce executive weekly report: total identified waste, implemented savings, top 10 optimization opportunities, cost trend analysis, department/team breakdown

### Workflow 3: `monthly-ri-analysis` (runs 1st of month at 9am)

1. **collect-ri-data** (command) — Run python3 to parse reserved instance utilization data, compute coverage gaps and unused reservations
2. **analyze-ri-coverage** (agent: optimization-planner) — Using sequential-thinking, analyze RI portfolio: coverage by instance family, utilization of existing RIs, expiring reservations in next 90 days, purchase recommendations for high-usage on-demand instances. Decision: `purchase` (clear RI/SP candidates), `hold` (wait for more data), `modify` (exchange/modify existing RIs)
   - On `hold` → skip to `write-monthly-report`
   - On `purchase` or `modify` → continue to `write-monthly-report`
3. **write-monthly-report** (agent: report-generator) — Comprehensive monthly FinOps report: RI coverage analysis, savings plan recommendations, month-over-month cost trends, optimization scorecard

## Decision Contracts

### plan-optimizations
```yaml
required_fields: [verdict, reasoning, total_monthly_savings, resource_count, top_recommendations]
```
- `actionable` — Clear savings opportunities identified (>$100/mo total)
- `investigate` — Utilization data is ambiguous, need deeper analysis
- `minimal` — Savings below threshold, not worth actioning

### analyze-ri-coverage
```yaml
required_fields: [verdict, reasoning, ri_coverage_pct, potential_annual_savings, recommendations]
```
- `purchase` — Strong RI/SP purchase candidates identified
- `hold` — Insufficient data or volatile usage patterns
- `modify` — Existing RIs should be exchanged or modified

## Schedules

| Schedule | Cron | Workflow |
|---|---|---|
| daily-scan | `0 6 * * *` | daily-optimization-scan |
| weekly-report | `0 8 * * 1` | weekly-executive-report |
| monthly-ri-review | `0 9 1 * *` | monthly-ri-analysis |

## Directory Layout

```
examples/cloud-cost-optimizer/
├── .ao/workflows/
│   ├── agents.yaml
│   ├── phases.yaml
│   ├── workflows.yaml
│   ├── mcp-servers.yaml
│   └── schedules.yaml
├── config/
│   ├── thresholds.yaml          # Utilization thresholds, savings minimums
│   ├── resource-policies.yaml   # Per-resource-type optimization policies
│   └── teams.yaml               # Team/department cost allocation tags
├── data/
│   ├── sample-inventory.json    # Sample cloud resource inventory
│   ├── sample-utilization.csv   # Sample CPU/memory/network metrics
│   ├── sample-ri-portfolio.json # Sample reserved instance data
│   └── savings-history.json     # Historical savings tracker (updated daily)
├── scripts/
│   ├── ingest-resources.py      # Parse and normalize cloud exports
│   ├── format-actions.py        # Format recommendations into actionable YAML
│   ├── aggregate-weekly.py      # Aggregate daily results for weekly reports
│   └── collect-ri-data.py       # Parse RI utilization data
├── reports/                     # Generated reports land here
├── templates/
│   ├── daily-report.md          # Daily report template
│   ├── weekly-executive.md      # Weekly executive summary template
│   └── monthly-ri-review.md     # Monthly RI analysis template
├── CLAUDE.md
└── README.md
```

## Config Schemas

### thresholds.yaml
```yaml
utilization:
  idle_below: 5          # CPU% below this = idle
  underutilized_below: 30
  overutilized_above: 70
savings:
  minimum_monthly: 100   # Only action items above this threshold
  anomaly_increase_pct: 20  # Flag spend increases above this
orphans:
  snapshot_age_days: 90  # Snapshots older than this with no AMI
  volume_unattached_days: 7  # Unattached volumes older than this
ri:
  coverage_target_pct: 80  # Target RI coverage percentage
  expiry_warning_days: 90  # Warn on RIs expiring within this window
```

### resource-policies.yaml
```yaml
policies:
  ec2:
    allow_terminate: true
    allow_rightsize: true
    protected_tags: ["production", "critical"]
  rds:
    allow_terminate: false
    allow_rightsize: true
    min_retention_days: 30
  ebs:
    orphan_auto_snapshot: true
    orphan_terminate_after_days: 30
  elasticip:
    orphan_release: true
```

## Key Design Decisions

1. **Command phases for data crunching** — Python scripts handle CSV/JSON parsing, aggregation, and formatting. Agents focus on analysis and recommendations.
2. **Rework loop on ambiguous data** — When utilization data is unclear, the pipeline loops back for deeper analysis rather than making bad recommendations.
3. **Three schedule tiers** — Daily scans catch immediate waste, weekly reports track trends, monthly RI analysis handles long-term commitments.
4. **Savings tracking as persistent state** — data/savings-history.json accumulates over time, enabling trend analysis and ROI measurement.
5. **Protected resource tags** — resource-policies.yaml prevents accidental termination recommendations for production workloads.
6. **Haiku for ingestion/detection, Sonnet for analysis/planning** — Cost-effective model assignment matching task complexity.
