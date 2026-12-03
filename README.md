# Indian E-Commerce Transaction Analysis — EDA Capstone (C-DAC PG-DBDA)

End-to-end exploratory data analysis of ~2 million Indian e-commerce transactions
(Jan 2022 – Dec 2024): data-quality audit, 5-phase cleaning pipeline and business
analysis of returns, delivery, payments, regions, categories, customer segments
and time trends — on Databricks with PySpark.

## Key findings (full detail in `reports/`)

* **Returns:** flat 15.03% everywhere — the brief's 18% trend and “Electronics 3× Books” claim don't exist in the data; 80% of returns arrive within 25 days.
* **Delivery:** 100% on-time in all 13 states (~9 days) — no urban/rural, monsoon or interstate effect.
* **Payments:** all six modes ~16.7% each; shifting 20% of COD to UPI saves **₹0.8–1.6M/yr**.
* **Regional:** MH + DL = 27.1% of revenue (not 60%); AOV ₹5,180–5,300 in every state.
* **Customers:** 466,186 buyers, 3.17 orders each; CLV ≈ ₹16.5K in every segment; loyalty programme shows zero effect.
* **Growth:** flat YoY (₹290.5 → ₹290.1 → ₹291.4 Cr).
* **The real problem is data quality** — ~24% of raw rows carried corrupt values (duplicates, invalid discounts, price/GST/date inconsistencies), all fixed and logged.

## Repository structure

```
├── 01_data_ingestion      # raw-data profiling (schema, nulls, duplicates, categoricals)
├── 02_data_cleaning       # Phase 1-5 cleaning pipeline + export to the processed volume
├── 03_eda_analysis        # Sections A-H analysis + charts + key-findings summary
├── data/                  # data locations & conventions (raw data excluded from git)
├── reports/
│   ├── Data_Cleaning_Report.md
│   ├── EDA_Report.md
│   └── Executive_Summary.md
├── scripts/
│   ├── data_cleaning.py   # modular, reusable cleaning pipeline (mirrors 02)
│   └── make_charts.py     # regenerates the 8 key charts as PNGs
└── visualizations/        # chart index (PNGs are written to the processed volume)
```

*(The three notebooks sit at the repo root — move them into `notebooks/` before submission if the
course requires that layout; the links above are by name.)*

## Reproduction

1. **Notebooks (Databricks):** run `01_data_ingestion` → `02_data_cleaning` → `03_eda_analysis`
   in order. Stage 2 writes the cleaned Parquet/CSV + cleaning log to
   `/Volumes/eda-analysis/raw/processed/`; Stage 3 reads it back.
2. **Scripts:** `%run ./scripts/data_cleaning.py` (or `run_pipeline()`) reproduces the cleaning;
   `python make_charts.py` regenerates all charts.

## Data & conventions

* Raw CSV: 2,030,000 × 30; cleaned: 1,967,790 × 45 (30 original + 8 quality flags + 7 derived).
* *Revenue* = order value + GST on non-cancelled orders; *return rate* = returned orders ÷ all orders.
* Every imputation/fix is flagged (`*_imputed`, `discount_invalid`, …) so analyses can exclude it.

## Author

C-DAC PG-DBDA capstone project. Built and executed on Databricks (Spark, Unity Catalog volumes).
