# Data

Raw and cleaned datasets live in **Unity Catalog volumes** (excluded from git — see `.gitignore`).

| Dataset | Location | Size |
| --- | --- | --- |
| Raw CSV | `/Volumes/eda-analysis/raw/raw_csv/ecommerce-transactions-raw.csv` | 2,030,000 × 30 |
| Cleaned (analysis) | `/Volumes/eda-analysis/raw/processed/ecommerce_transactions_cleaned` (Parquet) | 1,967,790 × 45 |
| Cleaned (deliverable) | `/Volumes/eda-analysis/raw/processed/ecommerce_transactions_cleaned_csv` (single CSV) | 1,967,790 × 45 |
| Cleaning log | `/Volumes/eda-analysis/raw/processed/cleaning_log_csv` | every decision, rows affected, rationale |

**Cleaned-dataset column groups** (45 total):

* 30 original columns
* 8 quality flags: `seller_rating_imputed`, `customer_rating_imputed`, `shipping_cost_imputed`,
  `delivery_missing`, `discount_invalid`, `final_price_recomputed`, `gst_imputed`, `return_date_invalid`
* 7 derived: `order_value`, `revenue_incl_gst`, `days_to_return`, `is_interstate`,
  `order_year`, `order_month`, `order_dow`

**Conventions:** *revenue* = `order_value + gst_amount` on non-cancelled orders;
`payment_mode`/`loyalty_member` NULLs are labelled `'Unknown'`; GST rates are 5% (Books,
Clothing, Groceries), 12% (Home) and 18% (Beauty, Electronics, Furniture, Sports).

To download the cleaned CSV for submission: open the volume path above in Catalog Explorer
and use **Download** (it is a single ~300 MB file).
