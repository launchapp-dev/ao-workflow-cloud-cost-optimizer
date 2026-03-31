# Cloud Cost Optimizer — Agent Context

## What This Project Does

This is a FinOps pipeline that identifies cloud resource waste and generates prioritized
savings recommendations. It runs fully automated on a schedule:
- Daily at 6am: full resource scan → orphan detection → optimization plan → report
- Weekly Monday 8am: executive summary of week's findings
- Monthly 1st at 9am: reserved instance portfolio analysis

Cloud waste averages 32% of total spend. This pipeline's job is to find and eliminate it.

## Data Flow

```
data/sample-inventory.json   ─→  [ingest-resources.py]  ─→  data/current-inventory.json
data/sample-utilization.csv  ─┘
                                        │
                                        ▼
                              [utilization-analyzer]  ─→  data/utilization-analysis.json
                              [orphan-detector]        ─→  data/orphan-list.json
                                        │
                                        ▼
                              [optimization-planner]   ─→  data/optimization-plan.yaml
                              [format-actions.py]      ─→  data/action-items.yaml
                                        │
                                        ▼
                              [savings-tracker]        ─→  data/savings-history.json
                              [report-generator]       ─→  reports/daily/YYYY-MM-DD.md
```

## Key Files

- `config/thresholds.yaml` — idle/underutilized thresholds, savings minimums, orphan age limits
- `config/resource-policies.yaml` — per-type policies, protected tags (NEVER recommend terminating these)
- `config/pricing.yaml` — AWS on-demand pricing for savings calculations
- `data/savings-history.json` — persistent savings log (never delete entries)

## Critical Rules

1. **Never recommend terminating** resources tagged with values in `protected_tags` in resource-policies.yaml
2. **Production resources** require explicit human approval before termination — flag them but don't include in auto-action lists
3. **Savings calculations** must use pricing from `config/pricing.yaml`, not estimates
4. **History entries** in `data/savings-history.json` are append-only — never modify past entries
5. **All dollar amounts** in reports should be formatted to 2 decimal places with $ prefix

## Decision Verdicts

### plan-optimizations phase
- `actionable` — total monthly savings > $100 threshold (from thresholds.yaml)
- `investigate` — >30% of resources have LOW confidence utilization data
- `minimal` — total savings below threshold (triggers skip to savings log)

### analyze-ri-coverage phase
- `purchase` — clear RI/SP candidates identified (>$500/yr savings)
- `hold` — usage too variable for commitment (<60% uptime)
- `modify` — existing RIs covering wrong instance families

## Report Locations

| Report Type | Path Pattern |
|---|---|
| Daily optimization | `reports/daily/YYYY-MM-DD.md` |
| Weekly executive | `reports/weekly/YYYY-WW.md` |
| Monthly RI review | `reports/monthly/YYYY-MM.md` |

Use templates in `templates/` as the base structure for each report type.
