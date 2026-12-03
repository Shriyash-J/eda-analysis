# Visualizations

The eight key charts are rendered inline in `03_eda_analysis` and exported as PNGs to
`/Volumes/eda-analysis/raw/processed/visualizations/` by `scripts/make_charts.py`.

| File | Chart |
| --- | --- |
| `01_return_rate_by_state.png` | Return rate per state vs national average (~15%) |
| `02_days_to_return.png` | Distribution of days-to-return with 80th percentile (25 days) |
| `03_ontime_by_state.png` | On-time delivery % (≤15 days) per state vs 90% target |
| `04_revenue_by_state.png` | Revenue by state (₹ crore) — MH leads, no 60% concentration |
| `05_category_revenue.png` | Revenue by category (₹ crore) — near-even spread |
| `06_monthly_revenue_trend.png` | 36-month revenue trend — flat, no festival spikes |
| `07_payment_by_state.png` | COD vs UPI share per state — ~20% everywhere |
| `08_clv_by_segment.png` | Average 3-year CLV by segment — ~₹16.5K everywhere |

Regenerate all charts (after re-running the cleaning pipeline):

```
python scripts/make_charts.py
# or, with custom paths:
python scripts/make_charts.py --in <cleaned-parquet-path> --out <output-dir>
```

*(PNGs are written to the volume, not git, so the repo stays lightweight — see `.gitignore`.)*
