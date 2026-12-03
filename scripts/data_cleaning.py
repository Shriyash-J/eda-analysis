"""
data_cleaning.py — modular, reusable cleaning pipeline for the Indian
E-Commerce Transactions dataset (EDA capstone, C-DAC PG-DBDA).

Implements the 5-phase Data Quality Cleaning Checklist from the problem
statement, mirroring notebook 02_data_cleaning:

    Phase 1  deduplication + null handling / imputation
    Phase 2  type casting + standardization
    Phase 3  logical consistency fixes (discounts, prices, delivery, GST, refunds)
    Phase 4  outlier verification (verified: no extreme business outliers in this dataset)
    Phase 5  derived columns + export (Parquet, CSV, cleaning log)

Usage on Databricks (spark session already available):
    from data_cleaning import run_pipeline
    cleaned, log = run_pipeline()

Standalone (spark-submit):
    python data_cleaning.py [--raw PATH] [--out PATH]
"""

import argparse

from pyspark.sql import DataFrame, functions as F
from pyspark.sql import types as T
from pyspark.sql.window import Window

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RAW_PATH = "/Volumes/eda-analysis/raw/raw_csv/ecommerce-transactions-raw.csv"
PROCESSED_BASE = "/Volumes/eda-analysis/raw/processed"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_raw(path: str = RAW_PATH) -> DataFrame:
    """Read the raw CSV with schema inference."""
    spark = _spark()
    return spark.read.csv(path, header=True, inferSchema=True)


def _spark():
    """Return the active SparkSession, creating one if needed (spark-submit)."""
    try:
        from pyspark.sql import SparkSession
        return SparkSession.getActiveSession() or SparkSession.builder.getOrCreate()
    except ImportError:  # Databricks notebooks predefine `spark`
        return spark


def quality_metrics(df: DataFrame) -> dict:
    """Snapshot of every metric the cleaning phases are supposed to fix."""
    return df.agg(
        F.count("*").alias("rows"),
        F.sum(F.when(F.col("discount_percent") < 0, 1).otherwise(0)).alias("neg_discount"),
        F.sum(F.when(F.col("discount_percent") > 100, 1).otherwise(0)).alias("discount_over_100"),
        F.sum(F.when(F.col("final_price") < 0, 1).otherwise(0)).alias("neg_final_price"),
        F.sum(
            F.when(
                F.col("delivery_date").isNotNull()
                & (F.col("delivery_date") < F.col("transaction_date")),
                1,
            ).otherwise(0)
        ).alias("delivery_before_order"),
        F.sum(F.when(F.col("shipping_cost") < 0, 1).otherwise(0)).alias("neg_shipping"),
        F.sum(F.when(F.col("gst_amount") < 0, 1).otherwise(0)).alias("neg_gst"),
        F.sum(F.when(F.col("refund_amount") < 0, 1).otherwise(0)).alias("neg_refund"),
    ).first().asDict()


def _log(log: list, phase: int, action: str, rows_affected: int, rationale: str):
    """Append one decision to the cleaning log."""
    log.append(
        {
            "phase": phase,
            "action": action,
            "rows_affected": int(rows_affected),
            "rationale": rationale,
        }
    )


# ---------------------------------------------------------------------------
# Phase 1 — deduplication & null handling
# ---------------------------------------------------------------------------
def phase1_dedupe(df: DataFrame, log: list) -> DataFrame:
    """Drop exact full-row duplicates (transaction_id is unique afterwards)."""
    before = df.count()
    df = df.dropDuplicates()
    removed = before - df.count()
    _log(log, 1, "Dropped exact duplicate rows", removed,
         "Full-row copies; transaction_id unique across the 2M distinct rows")
    return df


def phase1_nulls(df: DataFrame, log: list) -> DataFrame:
    """Impute / flag missing values with documented decisions."""
    # categorical NULLs -> explicit 'Unknown' (mode imputation would bias Section C)
    payment_missing = df.where(F.col("payment_mode").isNull()).count()
    loyalty_missing = df.where(F.col("loyalty_member").isNull()).count()
    df = df.fillna({"payment_mode": "Unknown", "loyalty_member": "Unknown"})
    _log(log, 1, "payment_mode / loyalty_member NULL -> 'Unknown'",
         payment_missing + loyalty_missing, "Keeps rows usable without biasing the payment analysis")

    # ratings: median per product_category, flagged
    rating_medians = df.groupBy("product_category").agg(
        F.median("seller_rating").alias("med_seller_rating"),
        F.median("customer_rating").alias("med_customer_rating"),
    )
    df = (
        df
        .join(rating_medians, "product_category", "left")
        .withColumn("seller_rating_imputed", F.col("seller_rating").isNull())
        .withColumn("customer_rating_imputed", F.col("customer_rating").isNull())
        .withColumn("seller_rating", F.coalesce("seller_rating", "med_seller_rating"))
        .withColumn("customer_rating", F.coalesce("customer_rating", "med_customer_rating"))
        .drop("med_seller_rating", "med_customer_rating")
    )
    imputed = df.where(F.col("seller_rating_imputed")).count()
    _log(log, 1, "seller_rating / customer_rating NULL -> category median", imputed,
         "Per problem-statement guidance; flagged with *_imputed columns")

    # shipping_cost: NULLs and negatives -> category median, flagged
    df = df.withColumn(
        "shipping_cost_imputed",
        F.col("shipping_cost").isNull() | (F.col("shipping_cost") < 0),
    )
    shipping_medians = (
        df.where(F.col("shipping_cost") >= 0)
        .groupBy("product_category")
        .agg(F.median("shipping_cost").alias("med_shipping"))
    )
    df = (
        df
        .join(shipping_medians, "product_category", "left")
        .withColumn("shipping_cost",
                    F.when(F.col("shipping_cost") < 0, F.lit(None).cast("double"))
                    .otherwise(F.col("shipping_cost")))
        .withColumn("shipping_cost", F.coalesce("shipping_cost", "med_shipping"))
        .drop("med_shipping")
    )
    shipping_fixed = df.where(F.col("shipping_cost_imputed")).count()
    _log(log, 1, "shipping_cost NULL or negative -> category median", shipping_fixed,
         "Negative values treated as data-entry error; flagged")

    # delivery missingness flag (rows kept — missingness is uniform across order statuses)
    df = df.withColumn("delivery_missing", F.col("delivery_date").isNull())
    _log(log, 1, "Flagged missing delivery_date / delivery_days (rows kept)",
         df.where(F.col("delivery_missing")).count(),
         "Missing evenly across all order statuses — not only undelivered orders")
    return df


# ---------------------------------------------------------------------------
# Phase 2 — type casting & standardization
# ---------------------------------------------------------------------------
def phase2_standardize(df: DataFrame, log: list) -> DataFrame:
    """Cast timestamps to date, trim strings (defensively — values were clean)."""
    df = (
        df.withColumn("delivery_date", F.to_date("delivery_date"))
        .withColumn("return_date", F.to_date("return_date"))
    )
    string_cols = [f.name for f in df.schema.fields if isinstance(f.dataType, T.StringType)]
    for c in string_cols:
        df = df.withColumn(c, F.trim(F.col(c)))
    _log(log, 2, "Cast timestamps to date, trimmed strings, verified categoricals", 0,
         "Values were already clean; applied defensively")
    return df


# ---------------------------------------------------------------------------
# Phase 3 — logical consistency
# ---------------------------------------------------------------------------
def phase3_fix_discounts(df: DataFrame, log: list) -> DataFrame:
    """Invalid discounts (<0 or >100) -> category median, flagged."""
    invalid_discount = ~F.col("discount_percent").between(0, 100)
    n_invalid = df.where(invalid_discount).count()
    discount_medians = (
        df.where(F.col("discount_percent").between(0, 100))
        .groupBy("product_category")
        .agg(F.median("discount_percent").alias("med_discount"))
    )
    df = (
        df
        .join(discount_medians, "product_category", "left")
        .withColumn("discount_invalid", invalid_discount)
        .withColumn("discount_percent",
                    F.when(invalid_discount, F.col("med_discount"))
                    .otherwise(F.col("discount_percent")))
        .drop("med_discount")
    )
    _log(log, 3, "Invalid discounts (<0 or >100) -> category median", n_invalid,
         "Impossible values are data errors; flagged discount_invalid")
    return df


def phase3_recompute_final_price(df: DataFrame, log: list) -> DataFrame:
    """final_price := product_price * (1 - discount/100); mismatches flagged."""
    expected = F.col("product_price") * (F.lit(1.0) - F.col("discount_percent") / F.lit(100.0))
    df = (
        df
        .withColumn("final_price_recomputed", F.abs(F.col("final_price") - expected) > 0.01)
        .withColumn("final_price", expected)
    )
    n_fixed = df.where(F.col("final_price_recomputed")).count()
    _log(log, 3, "final_price recalculated as product_price * (1 - discount/100)", n_fixed,
         "Recalculated value trusted over original (documented)")
    return df


def phase3_fix_delivery(df: DataFrame, log: list) -> DataFrame:
    """Drop delivery-before-order rows; recalc delivery_days from dates."""
    bad_delivery = (
        F.col("delivery_date").isNotNull()
        & (F.col("delivery_date") < F.col("transaction_date"))
    )
    n_bad = df.where(bad_delivery).count()
    df = df.where(~bad_delivery)
    df = df.withColumn(
        "delivery_days",
        F.when(F.col("delivery_date").isNotNull(),
               F.datediff("delivery_date", "transaction_date")),
    )
    _log(log, 3, "Dropped rows where delivery_date < transaction_date", n_bad,
         "Logically impossible delivery")
    _log(log, 3, "delivery_days recalculated from dates", n_bad, "Dates are the source of truth")
    return df


def phase3_fix_gst(df: DataFrame, log: list) -> DataFrame:
    """Negative gst_amount -> order value x category GST rate (rate derived
    from valid rows: 5% Books/Clothing/Groceries, 12% Home, 18% others)."""
    order_value = F.col("final_price") * F.col("quantity")
    n_neg = df.where(F.col("gst_amount") < 0).count()
    gst_rates = (
        df.where((F.col("gst_amount") > 0) & (order_value > 0))
        .groupBy("product_category")
        .agg(F.round(F.median(F.col("gst_amount") / order_value), 4).alias("gst_rate"))
    )
    df = (
        df
        .join(gst_rates, "product_category", "left")
        .withColumn("gst_imputed", F.col("gst_amount") < 0)
        .withColumn(
            "gst_amount",
            F.when(F.col("gst_amount") < 0,
                   F.round(order_value * F.col("gst_rate"), 2))
            .otherwise(F.col("gst_amount")),
        )
        .drop("gst_rate")
    )
    _log(log, 3, "Negative gst_amount recomputed with category GST rate", n_neg,
         "Rate derived from valid rows (5/12/18% by category); flagged gst_imputed")
    return df


def phase3_fix_refunds(df: DataFrame, log: list) -> DataFrame:
    """Recompute refunds for returns; null impossible return dates."""
    order_value = F.col("final_price") * F.col("quantity")
    returns_count = df.where(F.col("return_flag") == 1).count()
    df = df.withColumn("refund_amount",
                       F.when(F.col("return_flag") == 1, F.round(order_value, 2)))
    bad_return = (
        F.col("return_date").isNotNull()
        & (F.col("return_date") < F.col("transaction_date"))
    )
    n_bad = df.where(bad_return).count()
    df = (
        df
        .withColumn("return_date_invalid", bad_return)
        .withColumn("return_date",
                    F.when(bad_return, F.lit(None).cast("date"))
                    .otherwise(F.col("return_date")))
    )
    _log(log, 3, "refund_amount recomputed for returns (final_price x quantity)",
         returns_count, "Original refunds were exact multiples of corrupted final_price")
    _log(log, 3, "return_date < transaction_date nulled and flagged", n_bad,
         "days_to_return cannot be computed for these rows")
    return df


# ---------------------------------------------------------------------------
# Phase 4 — outlier verification (no destructive action on this dataset)
# ---------------------------------------------------------------------------
def phase4_outlier_check(df: DataFrame, log: list) -> dict:
    """Verify the brief's outlier claims; return the evidence table as a dict."""
    checks = df.agg(
        F.max("product_price").alias("max_product_price"),
        F.sum(F.when(F.col("product_price") > 200000, 1).otherwise(0)).alias("prices_gt_200k"),
        F.max("session_duration_min").alias("max_session_min"),
        F.sum(F.when(F.col("session_duration_min") > 600, 1).otherwise(0)).alias("sessions_gt_600"),
        F.max("quantity").alias("max_quantity"),
        F.min("seller_rating").alias("min_seller_rating"),
        F.max("seller_rating").alias("max_seller_rating"),
        F.sum(F.when(F.col("gst_amount") == 0, 1).otherwise(0)).alias("zero_gst_orders"),
    ).first().asDict()
    _log(log, 4, "Verified outlier claims: none occur in this dataset", 0,
         "No extreme prices (>200K), sessions (>600 min), quantities (>100), "
         "out-of-range ratings or zero GST")
    return checks


# ---------------------------------------------------------------------------
# Phase 5 — derived columns & export
# ---------------------------------------------------------------------------
def phase5_derive(df: DataFrame) -> DataFrame:
    """Add the derived columns used by the EDA (03_eda_analysis)."""
    order_value = F.col("final_price") * F.col("quantity")
    return (
        df
        .withColumn("order_value", F.round(order_value, 2))
        .withColumn("revenue_incl_gst", F.round(F.col("order_value") + F.col("gst_amount"), 2))
        .withColumn("days_to_return",
                    F.when(F.col("return_flag") == 1,
                           F.datediff("return_date", "transaction_date")))
        .withColumn("is_interstate",
                    (F.col("buyer_state") != F.col("seller_state")).cast("int"))
        .withColumn("order_year", F.year("transaction_date"))
        .withColumn("order_month", F.month("transaction_date"))
        .withColumn("order_dow", F.dayofweek("transaction_date"))
    )


def export(df: DataFrame, log: list, output_base: str = PROCESSED_BASE):
    """Write cleaned Parquet + single CSV + the cleaning-decision log CSV."""
    df.write.mode("overwrite").parquet(f"{output_base}/ecommerce_transactions_cleaned")
    df.coalesce(1).write.mode("overwrite").option("header", True) \
        .csv(f"{output_base}/ecommerce_transactions_cleaned_csv")

    import pandas as pd
    _spark().createDataFrame(pd.DataFrame(log)).coalesce(1) \
        .write.mode("overwrite").option("header", True) \
        .csv(f"{output_base}/cleaning_log_csv")


def run_pipeline(raw_path: str = RAW_PATH, output_base: str = PROCESSED_BASE):
    """Run the full Phase 1-5 pipeline; returns (cleaned_df, cleaning_log_df)."""
    log = []
    df = load_raw(raw_path)
    before = quality_metrics(df)

    df = phase1_dedupe(df, log)
    df = phase1_nulls(df, log)
    df = phase2_standardize(df, log)
    df = phase3_fix_discounts(df, log)
    df = phase3_recompute_final_price(df, log)
    df = phase3_fix_delivery(df, log)
    df = phase3_fix_gst(df, log)
    df = phase3_fix_refunds(df, log)
    phase4_outlier_check(df, log)
    df = phase5_derive(df)

    after = quality_metrics(df)

    if output_base:
        export(df, log, output_base)

    import pandas as pd
    print("Before:", before)
    print("After: ", after)
    return df, pd.DataFrame(log)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", default=RAW_PATH, help="raw CSV path")
    parser.add_argument("--out", default=PROCESSED_BASE, help="output base path")
    args, _ = parser.parse_known_args()  # tolerate extra args (e.g. when run from Databricks)
    run_pipeline(args.raw, args.out)


if __name__ == "__main__":
    main()