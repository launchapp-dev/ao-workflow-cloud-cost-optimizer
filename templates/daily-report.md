# Daily Cloud Cost Optimization Report
**Date:** {{DATE}}
**Scan Completed:** {{TIMESTAMP}}
**Account:** {{ACCOUNT_ID}} | **Region:** {{REGION}}

---

## Summary

| Metric | Value |
|---|---|
| Total Resources Scanned | {{RESOURCE_COUNT}} |
| Idle Resources | {{IDLE_COUNT}} |
| Underutilized Resources | {{UNDERUTILIZED_COUNT}} |
| Orphaned Resources | {{ORPHAN_COUNT}} |
| **Total Identified Waste** | **${{TOTAL_WASTE}}/mo** |

---

## Top 5 Savings Opportunities

| # | Resource ID | Type | Current Cost | Action | Savings/Mo | Confidence |
|---|---|---|---|---|---|---|
| 1 | ... | ... | $... | ... | $... | ... |

---

## New Orphans Detected

| Resource ID | Type | Age (days) | Monthly Cost | Deletion Allowed |
|---|---|---|---|---|
| ... | ... | ... | $... | Yes/No |

---

## Anomaly Alert

*No anomalies detected* — or — **⚠️ ANOMALY: {{ANOMALY_DETAILS}}**

---

## 7-Day Savings Trend

| Date | Identified Waste/Mo | Orphan Count | Anomaly |
|---|---|---|---|
| ... | $... | ... | - |

---

## Action Items

### Immediate (High Confidence Terminations)
- [ ] Resource ID: `...` — Monthly savings: $... — Risk: LOW

### This Week (Right-sizing)
- [ ] Resource ID: `...` — Downsize from `...` to `...` — Monthly savings: $...

### Investigate
- [ ] Resource ID: `...` — Unclear utilization data — needs review
