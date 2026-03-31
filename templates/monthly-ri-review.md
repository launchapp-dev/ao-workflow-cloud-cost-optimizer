# Monthly FinOps Report — Reserved Instance Analysis
**Month:** {{YEAR}}-{{MONTH}}
**Prepared by:** Cloud Cost Optimizer Pipeline

---

## Month in Review

| Metric | Value |
|---|---|
| Total Cloud Spend | ${{TOTAL_SPEND}} |
| Total Identified Waste | ${{TOTAL_WASTE}} |
| Waste as % of Spend | {{WASTE_PCT}}% |
| RI Coverage | {{RI_COVERAGE_PCT}}% (target: 80%) |

---

## RI Coverage Analysis

| Instance Family | On-Demand | RI Covered | Coverage % | Monthly Gap Cost |
|---|---|---|---|---|
| m5 | ... | ... | ...% | $... |
| c5 | ... | ... | ...% | $... |
| r5 | ... | ... | ...% | $... |

**Overall Coverage: {{OVERALL_COVERAGE_PCT}}%** (Target: 80%)

---

## Expiring Reservations (Next 90 Days)

| RI ID | Instance Type | Quantity | Expiry Date | Days Left | Monthly Cost | Renewal Action |
|---|---|---|---|---|---|---|
| ... | ... | ... | ... | ... | $... | Renew/Modify/Let expire |

---

## Purchase Recommendations

| Instance Family | Quantity | Commitment | Monthly Savings | Break-even |
|---|---|---|---|---|
| ... | ... | 1-year No Upfront | $... | X months |

---

## Savings Plan vs RI Comparison (Top 3 Families)

| Family | RI Monthly Cost | SP Monthly Cost | Recommendation |
|---|---|---|---|
| m5 | $... | $... | ... |

---

## Month-over-Month Scorecard

| Metric | {{PRIOR_MONTH}} | {{THIS_MONTH}} | Change |
|---|---|---|---|
| RI Coverage % | ...% | ...% | ±% |
| Wasted RI Count | ... | ... | ±... |
| On-Demand Spend | $... | $... | ±% |

---

## Next Month Action Plan

| # | Action | Est. Annual Savings | Owner | Due Date |
|---|---|---|---|---|
| 1 | Purchase X RIs for m5.xlarge | $... | Platform | {{DATE}} |
