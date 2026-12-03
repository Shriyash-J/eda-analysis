# Exploratory Data Analysis Report

**Project:** Indian E-Commerce Transaction Analysis (EDA Capstone, C-DAC PG-DBDA)
**Data:** 1,967,790 cleaned transactions, Jan 2022 – Dec 2024 (see Data Cleaning Report)
**Pipeline:** `notebooks/03_eda_analysis` · charts in `visualizations/` (regenerate with `scripts/make_charts.py`)

**Conventions:** *revenue* = `order_value + gst_amount` on non-cancelled orders (₹872.06 Cr over 3 years);
*return rate* = share of returned orders; refunds totalled ₹153.95 Cr.

---

## A. Returns analysis

**Overall return rate: 15.03%** (295,835 of 1,967,790 orders) — stable across every cut of the data:

* **By category** (claim: *Electronics 3× Books*): range is 14.92% (Sports) to 15.16% (Electronics) —
  a 0.24-pp spread, not a 3× gap.
* **By return reason** (claim: *size issues dominate Clothing*): all six reasons split almost evenly
  (~16.7% each) in every category; no category-specific reason stands out.
* **By state:** TN highest at 15.26%, GJ lowest at 14.93%.
* **By seller rating:** return rate ≈ 15% in every rating bin; Pearson correlation with returning = **0.0**.
* **Days-to-return:** 80% of returns occur within **25 days** of purchase, 95% within **29 days**
  (median 16) — the 30-day window is near-optimal.

**Finding:** returns are a flat ~15% tax on every order; the claimed rising trend (18%) and product-
quality drivers are **not present** in this data.

## B. Delivery analysis

**Delivery is uniformly excellent — 100% on-time (≤ 15 days) in all 13 states**, average ≈ 9.0 days
everywhere (MH fastest at 8.98, Others 9.03):

* The brief's claim of 60–95% on-time by state is **not reproducible** — no state falls below 100%.
* **Monsoon (Jun–Sep) vs rest of year:** 9.00 vs 9.00 days — no effect.
* **Interstate vs intrastate:** 9.00 vs 9.01 days — negligible.
* **Delivery time vs customer rating:** correlation ≈ **0.0013** — no measurable relationship.

## C. Payment-mode analysis

The brief claims COD over-reliance with low UPI in tier-2 states. Actual distribution:

| Payment mode | Orders | Share |
| --- | --- | --- |
| COD | 328,726 | 16.71% |
| UPI | 328,195 | 16.68% |
| Unknown (imputed) | 328,075 | 16.67% |
| Card | 327,783 | 16.66% |
| Wallet | 327,728 | 16.65% |
| Net Banking | 327,283 | 16.63% |

All six modes are statistically tied, and **every state** shows COD ≈ 20% and UPI ≈ 20% — no regional
skew. Payment mix does not vary by customer segment, device or browser, and return rates by mode
differ by ≤ 0.17 pp (UPI 14.95% vs COD 15.06%).

**Cost opportunity:** 246,344 COD transactions in 3 years (≈82,115/yr, non-cancelled). Shifting 20%
to UPI (at ₹50–100 handling cost per COD order) saves **₹0.8M–1.6M per year** with no downside —
UPI orders return at a slightly *lower* rate.

## D. Regional analysis

| State | Revenue (₹ Cr) | Share | Customers | AOV (₹) | Return rate |
| --- | --- | --- | --- | --- | --- |
| MH | 131.04 | 15.03% | 178,209 | 5,227 | 14.98% |
| DL | 105.12 | 12.05% | 148,936 | 5,232 | 15.02% |
| TN | 87.20 | 10.00% | 127,260 | 5,235 | 15.23% |
| KA | 86.97 | 9.97% | 127,755 | 5,191 | 15.06% |
| … | … | … | … | … | … |
| RJ | 26.32 | 3.02% | 42,650 | 5,213 | 15.02% |
| MP | 25.93 | 2.97% | 42,231 | 5,180 | 15.05% |

* **MH + DL generate 27.1% of revenue, not the claimed 60%** — the market is far more distributed.
* Revenue is proportional to customer count everywhere; **AOV is ₹5,180–5,300 in every state** —
  regional revenue gaps reflect audience size, not basket size.
* The top state (MH) differs from the rest only in scale: same 9-day delivery, same ratings, same
  ~15% returns, same category mix — no metropolitan service-quality divide.

## E. Category performance

All eight categories are near-clones: orders 184,082–185,002; revenue ₹100.73–115.52 Cr (11.55–13.25%
share); ratings 4.07; discounts 44.9–45.1%; return rates 14.92–15.19%. The meaningful difference is
**net margin after shipping and GST**:

| Category | Net as % of gross order value |
| --- | --- |
| Books / Clothing / Groceries (5% GST) | 94.6% |
| Home (12% GST) | 87.2% |
| Beauty / Electronics / Furniture / Sports (18% GST) | 80.7% |

Average shipping cost ≈ ₹0 (nearly all orders exceed the ₹500 free-shipping threshold). **Books,
Clothing and Groceries are the most margin-efficient categories; the 18%-GST cohort keeps ~₹81 of
every ₹100 of order value.**

## F. Customer segmentation & CLV

* 466,186 unique buyers, **3.17 orders each** over 3 years (range 1–14).
* Segments are equal-sized (~311K each) with identical behaviour: AOV ₹5,210–5,220, return rate
  ~15.0%, 3-year **CLV ≈ ₹16.5K in every segment** (median ≈ ₹12.1K) — the segment label carries
  no behavioural signal.
* **Loyalty members order exactly as often as non-members (2.32 vs 2.32 orders/user)** — the loyalty
  programme shows no measurable effect.

## G. Time trends

* Revenue is **flat**: ₹290.53 Cr (2022) → ₹290.14 Cr (2023, −0.13%) → ₹291.39 Cr (2024, +0.43%).
* No month stands out (₹23.76–24.84 Cr monthly average band) — **no Diwali/festival spike**;
  day-of-week differences < 2%.
* Return rate shows no seasonality either (14.74–15.20% across months, including Clothing).

## H. Outlier verification

Only 107 orders (0.005%) exceed ₹50K, spread thinly across categories. No deliveries >30 days, no
sessions >5 h, no zero-GST or negative-shipping rows remain after cleaning. Outliers are immaterial.

---

## The brief's claims vs. the data

| Claim in problem statement | What the data shows |
| --- | --- |
| Returns rose to 18%, Electronics 3× Books | Flat 15.03%; Electronics +0.24 pp vs Sports |
| Size issues dominate Clothing returns | All 6 return reasons evenly split in every category |
| On-time delivery 60–95% by state | 100% on-time in all states, ~9 days average |
| COD over-reliance, low tier-2 UPI | All modes ~16.7%; COD ≈ UPI ≈ 20% in every state |
| MH + DL = 60% of revenue | MH + DL = 27.1% |
| Business growing | −0.13% / +0.43% YoY — flat |

## Recommendations

1. **Shift 20% of COD to UPI** via QR-code incentives: **₹0.8M–1.6M/yr** handling savings, no
   return-rate downside.
2. **Keep the 30-day return window** — 95% of returns already land within 29 days; shortening it
   saves little and risks goodwill.
3. **Fix the ingestion pipeline** (dedup, discount/GST/price/date validation) — ~24% of raw rows
   carried corrupt values; any KPI built on the raw data is unreliable.
4. **Reallocate loyalty budget** — zero measurable effect on purchase frequency; redirect it to
   the COD→UPI push or a genuine acquisition play in MP/RJ (₹26 Cr each, healthy AOV ₹5,200).
5. **Lean into low-GST categories** (Books/Clothing/Groceries keep 94.6% of gross value vs 80.7%
   for 18%-GST categories) when margin matters.

> **Honesty note:** the extreme uniformity across states, categories, segments and time indicates a
> synthetically generated dataset; the business narrative in the brief is not reproducible from the
> data. The analysis above reports what the data actually shows.
