# Data Cleaning Report

**Project:** Indian E-Commerce Transaction Analysis (EDA Capstone, C-DAC PG-DBDA)
**Dataset:** `ecommerce-transactions-raw.csv` — 2,030,000 rows × 30 columns, Jan 2022 – Dec 2024
**Pipeline:** `notebooks/02_data_cleaning` / `scripts/data_cleaning.py` (Phases 1–5)
**Output:** 1,967,790 rows × 45 columns (clean + derived + flag columns)

---

## 1. Source-data profile

The raw CSV contains 2,030,000 transaction rows. `transaction_id` has 2,000,000 unique values —
the extra 30,000 rows are exact full-row duplicates. Missing values concentrate in seven columns;
everything else is fully populated:

| Column | Missing (raw) | Share | Nature |
| --- | --- | --- | --- |
| return_reason / return_date / refund_amount | 1,725,017 | 84.98% | **Structural** — null exactly when `return_flag = 0`; always present (and internally consistent) for returns |
| loyalty_member | 678,474 | 33.42% | Missing at random |
| delivery_date / delivery_days | 405,875 | 19.99% | Missing uniformly across **all** order statuses (≈20% of each) — not only undelivered orders |
| payment_mode | 338,420 | 16.67% | Missing at random |
| seller_rating / customer_rating | 203,413 | 10.02% | Missing at random |
| shipping_cost | 20,377 | 1.00% | Missing at random |

Logical-consistency defects in the raw data: 96,664 negative discounts, 96,804 discounts >100%,
92,048 negative final prices, 32,714 deliveries before the order date, 10,165 negative shipping
costs, 92,048 negative GST amounts and 13,914 negative refunds.

## 2. Cleaning decisions (all logged in `cleaning_log_csv`)

| Phase | Decision | Rows | Rationale |
| --- | --- | --- | --- |
| 1 | Dropped exact duplicate rows | 30,000 | Full-row copies; `transaction_id` unique across the 2M distinct rows |
| 1 | Kept structural return-field NULLs | 1,671,955 | NULL exactly when `return_flag = 0` — business-correct, not missing data; refunds equal `final_price × quantity` exactly for all 295,835 returns |
| 1 | `payment_mode` / `loyalty_member` NULL → `'Unknown'` | 328,075 / 657,520 | Mode imputation would bias the payment-mode analysis (Section C) |
| 1 | Ratings NULL → category median, flagged `*_imputed` | 197,090 each | Per problem-statement guidance; flags let analyses exclude imputed values |
| 1 | `shipping_cost` NULL or negative → category median, flagged | 29,598 | Negative values treated as data-entry error |
| 1 | Missing `delivery_date`/`delivery_days` **kept**, flagged `delivery_missing` | 399,817 | Missingness is uniform across order statuses → data gap, not business signal |
| 2 | Cast timestamps → date; trimmed all strings; verified categoricals | — | Values were already clean (no case mismatches, whitespace or mixed date formats found); applied defensively |
| 3 | Invalid discounts (<0 or >100) → category median, flagged `discount_invalid` | 187,576 | Impossible values are data errors |
| 3 | `final_price` := `product_price × (1 − discount/100)`, flagged `final_price_recomputed` | 276,708 | Recalculated value trusted over the original (0.01 tolerance) |
| 3 | Dropped rows with `delivery_date` < `transaction_date` | 32,210 | Logically impossible; `delivery_days` recalculated from dates |
| 3 | Negative `gst_amount` → order value × category GST rate, flagged `gst_imputed` | 89,257 | GST rates derived from valid rows: 5% Books/Clothing/Groceries, 12% Home, 18% Beauty/Electronics/Furniture/Sports |
| 3 | `refund_amount` recomputed for returns; impossible `return_date` nulled (0 found) | 295,835 | Original refunds were exact multiples of the corrupted `final_price` |
| 4 | Verified outlier claims — **none occur** | — | No prices >₹200K (max ₹75,485), no sessions >600 min (max 217), no quantities >100 (max 11), ratings already in [1, 5], no zero-GST orders, no negative user IDs |
| 5 | Added derived columns + exported | — | `order_value`, `revenue_incl_gst`, `days_to_return`, `is_interstate`, `order_year/month/dow`; Parquet + CSV written to the `processed` volume |

*Note: raw-baseline counts (e.g. 96,664 negative discounts) are slightly higher than rows-affected
in the cleaned data because deduplication and the dropped delivery rows removed part of each group.*

## 3. Before / after validation

| Metric | Before (raw) | After (clean) |
| --- | --- | --- |
| Rows | 2,030,000 | 1,967,790 |
| Negative discounts | 96,664 | 0 |
| Discounts > 100% | 96,804 | 0 |
| Negative final_price | 92,048 | 0 |
| Delivery before order | 32,714 | 0 |
| Negative shipping_cost | 10,165 | 0 |
| Negative gst_amount | 92,048 | 0 |
| Negative refund_amount | 13,914 | 0 |
| Duplicate transaction_id | 30,000 | 0 |
| Columns | 30 | 45 (30 original + 8 flags + 7 derived) |

## 4. Claimed vs. actual data-quality issues

Many issues listed in the problem statement **do not occur** in the delivered file: `transaction_id`
NULLs (0 found), negative `user_id`s (0), case/typo problems in categories (0), mixed date formats
(dates parsed cleanly on ingest), unclipped ratings (all in [1, 5]), extreme prices/sessions/quantities
(0), zero-GST orders (0) and return-flag mismatches (0). Conversely, `payment_mode` (16.67%) and
`loyalty_member` (33.42%) are missing far more than the stated 2%/5%.

## 5. Recommendations for the ingestion pipeline

1. Enforce a uniqueness constraint on `transaction_id` at load time (1.5% duplication rate).
2. Validate `discount_percent ∈ [0, 100]` at entry (~9.7% invalid) and compute `final_price`
   and `gst_amount` server-side rather than trusting uploaded values (~14% inconsistent).
3. Reject delivery/return dates earlier than the transaction date (1.6% of rows).
4. Instrument the capture of `payment_mode`, `delivery_date` and ratings — these gaps (17–40%)
   exceed the brief's expectations and limit payment and delivery analyses.