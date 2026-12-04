# Executive Summary

**Indian E-Commerce Transaction Analysis — EDA Capstone (C-DAC PG-DBDA)**
1,967,790 cleaned transactions · Jan 2022 – Dec 2024 · 8 categories · 13 states · ₹872.06 Cr revenue

---

## What we analyzed

The raw 2.03M-row transaction file was audited, cleaned (Phases 1–5) and explored across returns,
delivery, payments, regions, categories, customer segments and time. Every cleaning decision is
documented and flagged; every KPI below is computed on the cleaned dataset.

## Headline findings

1. **The business problems in the brief do not exist in this data.** Return rates sit at a flat **15.03%**
   everywhere (Electronics is only +0.24 pp above Sports, not 3×), delivery is **100% on-time** in every
   state (~9 days), payment modes are tied at ~16.7% each, and revenue is **flat YoY** (−0.13%, +0.43%).
   MH + DL contribute **27.1%** of revenue, not 60%.
2. **The genuine problem is data quality, not business performance.** 30,000 duplicate rows, ~10%
   invalid discounts, ~14% inconsistent final prices, ~4.6% negative GST and 32,210 impossible
   delivery dates were found and fixed — **~24% of raw rows carried corrupt values**.
3. **Customer economics are homogeneous.** 466,186 buyers average 3.17 orders over 3 years;
   3-year CLV ≈ ₹16.5K in **every** segment; loyalty members buy exactly as often as non-members.

## Top 3 recommendations

1. **Shift 20% of COD orders to UPI** (QR incentives at checkout): saves **₹0.8M–1.6M per year** in
   cash-handling costs (82,115 COD orders/yr × ₹50–100 × 20%), with zero return-rate downside
   (UPI 14.95% vs COD 15.06%).
2. **Keep the 30-day return window**: 95% of returns already arrive within 29 days and 80% within
   25 — a shorter window forfeits goodwill for negligible savings.
3. **Harden the ingestion pipeline** (unique `transaction_id`, discount/GST/price/date validation
   at entry) so leadership dashboards stop being distorted by corrupt values.

**Bonus:** reallocate the loyalty-programme budget — it shows no measurable effect on purchase
frequency — toward the COD→UPI push and acquisition in MP/RJ (₹26 Cr each, AOV ₹5,200, returns 15%).

*Full detail: `Data_Cleaning_Report.md` · `EDA_Report.md` · charts in `visualizations/`.*
