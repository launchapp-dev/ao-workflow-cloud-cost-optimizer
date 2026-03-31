# Cloud Cost Optimizer

FinOps pipeline that analyzes cloud resource usage, identifies idle and orphaned resources, recommends right-sizing and reserved instance purchases, tracks savings, and delivers executive dashboards — automated daily, weekly, and monthly.

## Workflow Diagram

```
DAILY OPTIMIZATION SCAN (6am daily)
────────────────────────────────────────────────────────────────────────

  [ingest-resources]      Python3: parse CSV/JSON exports, compute costs
         │
         ▼
  [analyze-utilization]   Sonnet: classify IDLE / UNDERUTILIZED / RIGHT-SIZED / OVERUTILIZED
         │
         ▼
  [detect-orphans]        Haiku: find unattached volumes, unused EIPs, stale snapshots
         │
         ▼
  [plan-optimizations]    Sonnet+sequential-thinking: decision phase
         │
    ┌────┴────────────────────────────┐
    │                                  │
  investigate                       actionable / minimal
    │ (rework ≤2x)                     │
    ▼                                  ▼
  [analyze-utilization]         [generate-actions]   Python3: format recommendations
                                        │
                                        ▼
                                [update-savings-log]  Haiku: anomaly detection, history update
                                        │
                                        ▼
                                [write-daily-report]  Sonnet: markdown report → reports/daily/


WEEKLY EXECUTIVE REPORT (Monday 8am)
──────────────────────────────────────

  [aggregate-weekly]       Python3: rollup 7-day daily results
         │
         ▼
  [write-executive-summary]  Sonnet: executive report → reports/weekly/


MONTHLY RI ANALYSIS (1st of month 9am)
───────────────────────────────────────

  [collect-ri-data]         Python3: parse RI portfolio, compute coverage gaps
         │
         ▼
  [analyze-ri-coverage]     Sonnet+sequential-thinking: decision phase
         │
    ┌────┴────────────┐
    │                  │
  hold              purchase / modify
    │                  │
    └────────┬─────────┘
             ▼
  [write-monthly-report]    Sonnet: comprehensive FinOps report → reports/monthly/
```

## Quick Start

```bash
cd examples/cloud-cost-optimizer
ao daemon start

# Run the daily scan now (instead of waiting for 6am schedule)
ao workflow run daily-optimization-scan

# Or queue with custom input
ao queue enqueue \
  --title "cloud-cost-optimizer" \
  --description "Daily cost scan" \
  --workflow-ref daily-optimization-scan

# Watch progress
ao daemon stream --pretty

# Check output
cat reports/daily/$(date +%Y-%m-%d).md
```

## Agents

| Agent | Model | Role |
|---|---|---|
| **resource-scanner** | claude-haiku-4-5 | Ingests cloud resource exports, normalizes inventory, computes costs |
| **utilization-analyzer** | claude-sonnet-4-6 | Classifies resources by utilization tier (IDLE/UNDERUTILIZED/RIGHT-SIZED) |
| **orphan-detector** | claude-haiku-4-5 | Finds unattached volumes, unused EIPs, stale snapshots, idle LBs |
| **optimization-planner** | claude-sonnet-4-6 | Generates prioritized recommendations with savings estimates |
| **savings-tracker** | claude-haiku-4-5 | Maintains historical savings log, detects spend anomalies |
| **report-generator** | claude-sonnet-4-6 | Produces daily/weekly/monthly markdown reports for executives |

## AO Features Demonstrated

| Feature | Where Used |
|---|---|
| **Scheduled workflows** | Daily scan (6am), weekly report (Mon 8am), monthly RI review (1st 9am) |
| **Decision contracts** | `plan-optimizations` and `analyze-ri-coverage` phases use structured verdicts |
| **Rework loops** | `investigate` verdict on ambiguous utilization data loops back to re-analyze |
| **Phase routing** | `minimal` savings verdict skips `generate-actions` directly to savings log |
| **Command phases** | Python3 scripts handle CSV/JSON parsing, aggregation, and formatting |
| **Multi-model agents** | Haiku for ingestion/detection (speed), Sonnet for analysis/planning (reasoning) |
| **MCP: sequential-thinking** | Used in `optimization-planner` for multi-step RI portfolio analysis |
| **Output contracts** | Structured JSON schemas defined in directives for all data-producing phases |

## Requirements

### MCP Servers (auto-installed via npx)
- `@modelcontextprotocol/server-filesystem` — read/write local files
- `@modelcontextprotocol/server-sequential-thinking` — structured reasoning for RI analysis

### Tools
- `python3` (3.9+) with `pyyaml` (`pip install pyyaml`)
- `ao` CLI with daemon

### Cloud Data
The pipeline works from file exports. To populate with real data:

1. **AWS Cost Explorer exports** → `data/sample-inventory.json` format
2. **CloudWatch metrics CSV** → `data/sample-utilization.csv` format
3. **RI utilization exports** → `data/sample-ri-portfolio.json` format

Sample data is included to run the pipeline immediately without cloud credentials.

## Directory Structure

```
cloud-cost-optimizer/
├── .ao/workflows/
│   ├── agents.yaml          # 6 agents across 3 models
│   ├── phases.yaml          # 12 phases: command + agent + decisions
│   ├── workflows.yaml       # 3 workflow pipelines
│   ├── mcp-servers.yaml     # filesystem + sequential-thinking
│   └── schedules.yaml       # 3 cron schedules
├── config/
│   ├── thresholds.yaml      # Utilization thresholds, savings minimums
│   ├── resource-policies.yaml  # Per-type optimization policies, protected tags
│   ├── teams.yaml           # Team/department cost allocation
│   └── pricing.yaml         # AWS on-demand pricing (us-east-1)
├── data/
│   ├── sample-inventory.json   # Sample cloud resource inventory (14 resources)
│   ├── sample-utilization.csv  # Sample CPU/memory/network metrics
│   ├── sample-ri-portfolio.json  # Sample RI portfolio with coverage gaps
│   └── savings-history.json    # 7-day savings history (seed data)
├── scripts/
│   ├── ingest-resources.py     # Normalize cloud exports
│   ├── format-actions.py       # Format recommendations → actionable YAML
│   ├── aggregate-weekly.py     # Rollup daily results for weekly reports
│   └── collect-ri-data.py      # Parse RI utilization, compute coverage
├── reports/
│   ├── daily/               # YYYY-MM-DD.md daily reports
│   ├── weekly/              # YYYY-WW.md weekly executive reports
│   └── monthly/             # YYYY-MM.md monthly RI reviews
├── templates/               # Report templates used by report-generator
├── CLAUDE.md
└── README.md
```

## Customization

**Adjust thresholds** in `config/thresholds.yaml`:
- Lower `idle_below` to be more aggressive with idle detection
- Raise `minimum_monthly` to only surface larger savings opportunities
- Adjust `anomaly_increase_pct` to tune spend anomaly sensitivity

**Protect resources** in `config/resource-policies.yaml`:
- Add instance IDs to protected tags to exclude from all recommendations
- Set `allow_terminate: false` for resource types that should never be auto-terminated

**Add teams** in `config/teams.yaml`:
- Map tag values to team names for department-level waste reporting
