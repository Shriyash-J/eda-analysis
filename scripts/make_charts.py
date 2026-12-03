"""
make_charts.py — regenerates the key EDA visualizations (notebook 03) from
the cleaned dataset and saves them as PNG files.

Usage on Databricks:
    %run ./scripts/make_charts.py   or   python make_charts.py [--in PATH] [--out DIR]

Outputs (written to OUTPUT_DIR in the processed volume):
    01_return_rate_by_state.png     02_days_to_return.png
    03_ontime_by_state.png          04_revenue_by_state.png
    05_category_revenue.png         06_monthly_revenue_trend.png
    07_payment_by_state.png         08_clv_by_segment.png
"""

import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from pyspark.sql import functions as F
from pyspark.sql.window import Window

CLEAN_PATH = "/Volumes/eda-analysis/raw/processed/ecommerce_transactions_cleaned"
OUTPUT_DIR = "/Volumes/eda-analysis/raw/processed/visualizations"


def _spark():
    try:
        from pyspark.sql import SparkSession
        return SparkSession.getActiveSession() or SparkSession.builder.getOrCreate()
    except ImportError:
        return spark


def _save(fig, name, out_dir):
    import os
    os.makedirs(out_dir, exist_ok=True)  # no-op if the directory already exists
    path = f"{out_dir}/{name}"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


def make_charts(clean_path=CLEAN_PATH, out_dir=OUTPUT_DIR):
    spark = _spark()
    df = spark.read.parquet(clean_path)
    rev = df.where(F.col("order_status") != "Cancelled")

    # 01 — return rate by buyer state
    p = (df.groupBy("buyer_state")
           .agg((F.round(F.sum("return_flag") / F.count("*") * 100, 2)).alias("rate"))
           .toPandas().sort_values("rate", ascending=False))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(p["buyer_state"], p["rate"], color="#f28e2b")
    ax.axhline(p["rate"].mean(), color="grey", ls="--",
               label=f"national average = {p['rate'].mean():.1f}%")
    ax.set(title="Return rate by buyer state", ylabel="return rate (%)")
    ax.legend()
    _save(fig, "01_return_rate_by_state.png", out_dir)

    # 02 — days to return
    d2r = df.where(F.col("return_flag") == 1).select("days_to_return").toPandas()
    p80 = float(d2r["days_to_return"].quantile(0.8))
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.hist(d2r["days_to_return"].dropna(), bins=40, color="#4e79a7")
    ax.axvline(p80, color="red", ls="--", label=f"80th percentile = {p80:.0f} days")
    ax.set(title="Distribution of days to return", xlabel="days after purchase", ylabel="returns")
    ax.legend()
    _save(fig, "02_days_to_return.png", out_dir)

    # 03 — on-time delivery % by state (<= 15 days)
    delivered = df.where(~F.col("delivery_missing"))
    p = (delivered.groupBy("buyer_state")
         .agg((F.round(F.avg(F.when(F.col("delivery_days") <= 15, 1.0).otherwise(0.0)) * 100, 2)).alias("pct"))
         .toPandas().sort_values("pct"))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(p["buyer_state"], p["pct"], color="#59a14f")
    ax.axhline(90, color="red", ls="--", label="target = 90%")
    ax.set(title="On-time delivery (<= 15 days) by buyer state", ylabel="on-time (%)", ylim=(0, 105))
    ax.legend()
    _save(fig, "03_ontime_by_state.png", out_dir)

    # 04 — revenue by state
    p = (rev.groupBy("buyer_state")
         .agg((F.round(F.sum("revenue_incl_gst") / 1e7, 2)).alias("cr"))
         .toPandas().sort_values("cr", ascending=False))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(p["buyer_state"], p["cr"], color="#4e79a7")
    ax.set(title="Revenue by buyer state (₹ crore, incl. GST, non-cancelled)", ylabel="₹ crore")
    _save(fig, "04_revenue_by_state.png", out_dir)

    # 05 — revenue by category
    p = (rev.groupBy("product_category")
         .agg((F.round(F.sum("revenue_incl_gst") / 1e7, 2)).alias("cr"))
         .toPandas().sort_values("cr", ascending=False))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(p["product_category"], p["cr"], color="#76b7b2")
    ax.set(title="Revenue by category (₹ crore, non-cancelled)", ylabel="₹ crore")
    plt.xticks(rotation=30)
    _save(fig, "05_category_revenue.png", out_dir)

    # 06 — monthly revenue trend
    p = (rev.groupBy("order_year", "order_month")
         .agg((F.round(F.sum("revenue_incl_gst") / 1e7, 2)).alias("cr"))
         .orderBy("order_year", "order_month").toPandas())
    p["ym"] = p["order_year"].astype(str) + "-" + p["order_month"].astype(str).str.zfill(2)
    fig, ax = plt.subplots(figsize=(13, 4.5))
    ax.plot(range(len(p)), p["cr"], color="#4e79a7", marker="o", markersize=3)
    ax.set_xticks(range(0, len(p), 3))
    ax.set_xticklabels(p["ym"][::3], rotation=45)
    ax.set(title="Monthly revenue trend (₹ crore, non-cancelled)", ylabel="₹ crore")
    _save(fig, "06_monthly_revenue_trend.png", out_dir)

    # 07 — COD vs UPI share by state
    p = (df.where(F.col("payment_mode") != "Unknown")
         .groupBy("buyer_state")
         .agg((F.round(F.avg(F.when(F.col("payment_mode") == "COD", 1.0)) * 100, 1)).alias("COD"),
              (F.round(F.avg(F.when(F.col("payment_mode") == "UPI", 1.0)) * 100, 1)).alias("UPI"))
         .toPandas().sort_values("COD", ascending=False))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    x = range(len(p))
    ax.bar([i - 0.2 for i in x], p["COD"], width=0.4, label="COD", color="#e15759")
    ax.bar([i + 0.2 for i in x], p["UPI"], width=0.4, label="UPI", color="#4e79a7")
    ax.set_xticks(list(x))
    ax.set_xticklabels(p["buyer_state"])
    ax.set(title="COD vs UPI share of orders by state", ylabel="share of orders (%)")
    ax.legend()
    _save(fig, "07_payment_by_state.png", out_dir)

    # 08 — average 3-year CLV by segment
    p = (rev.groupBy("user_id")
         .agg(F.sum("order_value").alias("clv"), F.first("customer_segment").alias("segment"))
         .groupBy("segment")
         .agg((F.round(F.avg("clv"), 0)).alias("avg_clv"))
         .toPandas().sort_values("avg_clv", ascending=False))
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(p["segment"], p["avg_clv"], color="#edc948")
    ax.set(title="Average 3-year CLV by customer segment", ylabel="₹ per user")
    _save(fig, "08_clv_by_segment.png", out_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="clean", default=CLEAN_PATH, help="cleaned parquet path")
    parser.add_argument("--out", default=OUTPUT_DIR, help="output directory")
    args, _ = parser.parse_known_args()  # tolerate extra args (e.g. when run from Databricks)
    make_charts(args.clean, args.out)


if __name__ == "__main__":
    main()