"""Phase 2: Reproducible Data Cleaning and Validation Pipeline.

Project: The 00:00 IST Ledger (Zippto Night Owl)
Reads raw competition files from data/raw/1797833337810-zippto_night_owl_v1.1/
without modifying them, validates data-quality invariants, applies documented
cleaning rules, and writes typed Parquet outputs to data/cleaned/.

Does NOT calculate final competition answers.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
CLEAN_DIR = REPO_ROOT / "data" / "cleaned"

IST_TZ = "Asia/Kolkata"
LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00", tz=IST_TZ)

CITY_SPELLING_MAP: dict[str, str] = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

RAW_FILES = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json",
    "questions.md",
    "README.md",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_raw_checksums() -> dict[str, str]:
    return {name: sha256_file(RAW_DIR / name) for name in RAW_FILES}


def standardize_timestamps_to_ist(df: pd.DataFrame) -> pd.Series:
    """Convert mixed UTC (legacy_pos) and naive IST (app) strings to IST."""
    expected_sources = {"app", "legacy_pos"}
    observed_sources = set(df["source_system"].unique())
    if not observed_sources.issubset(expected_sources):
        raise ValueError(f"Unexpected source_system values: {observed_sources - expected_sources}")

    utc_mask = df["source_system"] == "legacy_pos"
    app_mask = df["source_system"] == "app"

    # Validate format consistency before parsing
    utc_ends_z = df.loc[utc_mask, "created_at"].str.endswith("Z").all()
    if not utc_ends_z:
        raise ValueError("Found legacy_pos timestamp not ending with 'Z'.")
    app_no_z = (~df.loc[app_mask, "created_at"].str.endswith("Z")).all()
    if not app_no_z:
        raise ValueError("Found app timestamp unexpectedly ending with 'Z'.")

    utc_parsed = pd.to_datetime(
        df.loc[utc_mask, "created_at"],
        format="%Y-%m-%dT%H:%M:%SZ",
        utc=True,
        errors="raise",
    ).dt.tz_convert(IST_TZ)

    app_parsed = pd.to_datetime(
        df.loc[app_mask, "created_at"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise",
    ).dt.tz_localize(IST_TZ)

    combined = pd.concat([utc_parsed, app_parsed]).sort_index()
    if combined.isna().any():
        raise ValueError(f"Null timestamps after IST standardization: {int(combined.isna().sum())}")
    if len(combined) != len(df):
        raise ValueError("Timestamp series length mismatch after standardization.")
    return combined


def add_time_flags(df: pd.DataFrame, ts_col: str, prefix: str = "order") -> pd.DataFrame:
    """Add order_date_ist, order_hour_ist, is_night, is_since_launch from an IST timestamp."""
    out = df.copy()
    ts = out[ts_col]
    if str(ts.dt.tz) != IST_TZ:
        raise ValueError(f"Column {ts_col} must be timezone-aware {IST_TZ}, got {ts.dt.tz}")
    out[f"{prefix}_date_ist"] = ts.dt.date
    out[f"{prefix}_hour_ist"] = ts.dt.hour.astype("int64")
    out["is_night"] = out[f"{prefix}_hour_ist"].isin([0, 1, 2, 3])
    out["is_since_launch"] = ts >= LAUNCH_TS_IST
    return out


def clean_pipeline() -> dict[str, Any]:
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw dataset directory not found: {RAW_DIR}")

    checksums_before = snapshot_raw_checksums()
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load raw data (read-only)
    orders_raw = pd.read_csv(RAW_DIR / "orders.csv", low_memory=False)
    customers_raw = pd.read_csv(RAW_DIR / "customers.csv", low_memory=False)
    stores_raw = pd.read_csv(RAW_DIR / "stores.csv", low_memory=False)
    riders_raw = pd.read_csv(RAW_DIR / "riders.csv", low_memory=False)
    exp_raw = pd.read_csv(RAW_DIR / "experiment_assignment.csv", low_memory=False)
    cost_rider_raw = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv", low_memory=False)

    # 2. Raw baseline metrics (before any cleaning)
    raw_orders_rows = int(len(orders_raw))
    raw_unique_order_ids = int(orders_raw["order_id"].nunique())
    raw_exact_dup_rows = int(orders_raw.duplicated().sum())
    raw_dup_order_id_rows = int(orders_raw.duplicated(subset=["order_id"]).sum())
    raw_dup_order_id_unique = int((orders_raw["order_id"].value_counts() > 1).sum())
    raw_dup_by_status = {
        str(k): int(v)
        for k, v in orders_raw.loc[orders_raw.duplicated(subset=["order_id"])]
        .groupby("status")
        .size()
        .to_dict()
        .items()
    }
    raw_exact_dup_by_status = {
        str(k): int(v)
        for k, v in orders_raw.loc[orders_raw.duplicated()]
        .groupby("status")
        .size()
        .to_dict()
        .items()
    }
    raw_dup_test_rows = int(orders_raw.loc[orders_raw["is_test"]].duplicated(subset=["order_id"]).sum())
    raw_dup_nontest_rows = int(orders_raw.loc[~orders_raw["is_test"]].duplicated(subset=["order_id"]).sum())

    raw_utc_source_count = int((orders_raw["source_system"] == "legacy_pos").sum())
    raw_utc_z_count = int(orders_raw["created_at"].astype(str).str.endswith("Z").sum())
    if raw_utc_source_count != raw_utc_z_count:
        raise AssertionError(
            f"Mismatch between legacy_pos count ({raw_utc_source_count}) and 'Z'-suffix count ({raw_utc_z_count})."
        )
    raw_app_count = int((orders_raw["source_system"] == "app").sum())

    raw_status_counts = {str(k): int(v) for k, v in orders_raw["status"].value_counts().to_dict().items()}
    allowed_statuses = {"DELIVERED", "CANCELLED", "REFUNDED"}
    unexpected_statuses = set(raw_status_counts.keys()) - allowed_statuses
    if unexpected_statuses:
        raise AssertionError(f"Unexpected order statuses found: {unexpected_statuses}")

    raw_test_rows = int(orders_raw["is_test"].sum())
    raw_test_unique_order_ids = int(orders_raw.loc[orders_raw["is_test"], "order_id"].nunique())
    raw_test_by_status = {
        str(k): int(v)
        for k, v in orders_raw.loc[orders_raw["is_test"], "status"].value_counts().to_dict().items()
    }
    raw_city_nunique = int(orders_raw["city"].nunique())
    raw_city_ws_rows = int((orders_raw["city"].astype(str) != orders_raw["city"].astype(str).str.strip()).sum())

    # Validate dimension primary keys are unique and null-free
    assert customers_raw["customer_id"].is_unique and customers_raw["customer_id"].isna().sum() == 0
    assert stores_raw["store_id"].is_unique and stores_raw["store_id"].isna().sum() == 0
    assert riders_raw["rider_id"].is_unique and riders_raw["rider_id"].isna().sum() == 0
    assert exp_raw["customer_id"].is_unique and exp_raw["customer_id"].isna().sum() == 0
    assert cost_rider_raw["hour"].is_unique and len(cost_rider_raw) == 24

    # 3. Standardize timestamps to timezone-aware IST
    orders = orders_raw.copy()
    orders["created_at_raw"] = orders["created_at"]
    orders["created_at_ist"] = standardize_timestamps_to_ist(orders)

    # 4. Standardize city using canonical store mapping (+ verify raw spelling map agrees 100%)
    orders["city_raw"] = orders["city"]
    city_mapped = orders["city_raw"].astype(str).str.strip().str.lower().map(CITY_SPELLING_MAP)
    unmapped_city_count = int(city_mapped.isna().sum())
    if unmapped_city_count > 0:
        bad_vals = sorted(orders.loc[city_mapped.isna(), "city_raw"].unique().tolist())
        raise AssertionError(f"Unmapped raw city strings ({unmapped_city_count}): {bad_vals}")

    orders = orders.merge(
        stores_raw[["store_id", "city", "night_enabled"]].rename(columns={"city": "store_city"}),
        on="store_id",
        how="left",
        validate="many_to_one",
    )
    unmatched_stores = int(orders["store_city"].isna().sum())
    if unmatched_stores > 0:
        raise AssertionError(f"Orders with unmatched store_id: {unmatched_stores}")

    raw_city_mismatch_vs_store = int((orders["city_raw"] != orders["store_city"]).sum())
    mapped_vs_store_mismatch = int((city_mapped != orders["store_city"]).sum())
    if mapped_vs_store_mismatch > 0:
        raise AssertionError(f"Normalized city disagrees with store canonical city on {mapped_vs_store_mismatch} rows.")

    orders["city"] = orders["store_city"]
    orders = orders.drop(columns=["store_city"])

    # 5. Validate raw order_id has no nulls and duplicate conflicts are ONLY formatting differences, then dedup deterministically
    raw_null_order_ids = int(orders_raw["order_id"].isna().sum())
    if raw_null_order_ids > 0:
        raise AssertionError(f"Found {raw_null_order_ids} null order_id values in raw orders.csv before deduplication.")

    dup_oids = orders["order_id"].value_counts()
    dup_oids = dup_oids[dup_oids > 1].index
    dup_df = orders.loc[orders["order_id"].isin(dup_oids)]

    substantive_cols = [
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at_ist",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
    ]
    substantive_conflicts: dict[str, int] = {}
    for col in substantive_cols:
        n_conflict = int((dup_df.groupby("order_id")[col].nunique(dropna=False) > 1).sum())
        substantive_conflicts[col] = n_conflict

    if any(v > 0 for v in substantive_conflicts.values()):
        raise AssertionError(f"Substantive conflicts found in duplicate order_ids: {substantive_conflicts}")

    raw_format_diffs = {
        col: int((dup_df.groupby("order_id")[col].nunique(dropna=False) > 1).sum())
        for col in ["city_raw", "created_at_raw", "source_system"]
    }

    # Deterministic preference: app over legacy_pos, canonical raw city string, no whitespace, then raw strings
    orders["_source_priority"] = orders["source_system"].map({"app": 0, "legacy_pos": 1}).astype("int64")
    orders["_city_canonical_rank"] = (orders["city_raw"] != orders["city"]).astype("int64")
    orders["_city_ws_rank"] = (orders["city_raw"] != orders["city_raw"].str.strip()).astype("int64")

    orders_dedup = (
        orders.sort_values(
            by=[
                "order_id",
                "_source_priority",
                "_city_canonical_rank",
                "_city_ws_rank",
                "created_at_raw",
                "city_raw",
            ],
            kind="mergesort",
        )
        .drop_duplicates(subset=["order_id"], keep="first")
        .drop(columns=["_source_priority", "_city_canonical_rank", "_city_ws_rank"])
        .reset_index(drop=True)
    )

    dedup_rows_removed = raw_orders_rows - len(orders_dedup)
    assert dedup_rows_removed == raw_dup_order_id_rows
    assert orders_dedup["order_id"].is_unique

    # 6. Exclude test orders (preserving them in excluded_test_orders.parquet for audit)
    nontest_test_id_leak = int(
        (
            (~orders_dedup["is_test"])
            & (
                (orders_dedup["customer_id"] == "C_TEST_QA")
                | orders_dedup["order_id"].astype(str).str.startswith("T")
            )
        ).sum()
    )
    if nontest_test_id_leak > 0:
        raise AssertionError(f"Non-test rows with QA customer_id or T-prefix found: {nontest_test_id_leak}")

    excluded_test_orders = orders_dedup.loc[orders_dedup["is_test"]].copy().reset_index(drop=True)
    orders_clean = orders_dedup.loc[~orders_dedup["is_test"]].copy().reset_index(drop=True)

    # Validate zero customer/rider/store orphans on clean non-test rows
    assert (~orders_clean["customer_id"].isin(customers_raw["customer_id"])).sum() == 0
    assert (~orders_clean["customer_id"].isin(exp_raw["customer_id"])).sum() == 0
    assert (~orders_clean["store_id"].isin(stores_raw["store_id"])).sum() == 0
    assert (~orders_clean["rider_id"].isin(riders_raw["rider_id"])).sum() == 0

    # 7. Separate delivered, cancelled, and refund records
    delivered = orders_clean.loc[orders_clean["status"] == "DELIVERED"].copy().reset_index(drop=True)
    cancelled = orders_clean.loc[orders_clean["status"] == "CANCELLED"].copy().reset_index(drop=True)
    refunds_raw = orders_clean.loc[orders_clean["status"] == "REFUNDED"].copy().reset_index(drop=True)
    assert len(delivered) + len(cancelled) + len(refunds_raw) == len(orders_clean)

    # Derived fields on delivered orders (including is_on_time)
    delivered = add_time_flags(delivered, "created_at_ist", prefix="order")
    if delivered["delivered_minutes"].isna().any() or delivered["promised_minutes"].isna().any():
        raise AssertionError("Null delivered_minutes or promised_minutes found on delivered orders.")
    delivered["is_on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]
    delivered = delivered.rename(columns={"created_at_ist": "order_created_at_ist"})

    # Derived fields on cancelled orders (no is_on_time)
    cancelled = add_time_flags(cancelled, "created_at_ist", prefix="order")
    cancelled = cancelled.rename(columns={"created_at_ist": "order_created_at_ist"})

    # 8. Link refunds to original delivered orders via -R suffix and inherit original order timestamp
    ends_with_r = refunds_raw["order_id"].astype(str).str.endswith("-R")
    refunds_without_r = int((~ends_with_r).sum())
    if refunds_without_r > 0:
        raise AssertionError(f"Found {refunds_without_r} refund rows without '-R' suffix.")

    refunds = refunds_raw.copy()
    refunds["original_order_id"] = refunds["order_id"].astype(str).str.removesuffix("-R")
    refunds = refunds.rename(
        columns={
            "order_id": "refund_order_id",
            "created_at_ist": "refund_created_at_ist",
            "created_at_raw": "refund_created_at_raw",
            "gmv": "refund_gmv",
        }
    )
    refunds["refund_date_ist"] = refunds["refund_created_at_ist"].dt.date
    refunds["refund_hour_ist"] = refunds["refund_created_at_ist"].dt.hour.astype("int64")
    refunds["refund_event_is_night"] = refunds["refund_hour_ist"].isin([0, 1, 2, 3])
    refunds["refund_event_is_since_launch"] = refunds["refund_created_at_ist"] >= LAUNCH_TS_IST

    orig_cols = delivered[
        [
            "order_id",
            "customer_id",
            "store_id",
            "rider_id",
            "city",
            "order_created_at_ist",
            "order_date_ist",
            "order_hour_ist",
            "is_night",
            "is_since_launch",
            "night_enabled",
            "gmv",
        ]
    ].rename(
        columns={
            "order_id": "original_order_id",
            "customer_id": "orig_customer_id",
            "store_id": "orig_store_id",
            "rider_id": "orig_rider_id",
            "city": "orig_city",
            "night_enabled": "orig_night_enabled",
            "gmv": "orig_gmv",
        }
    )

    refunds = refunds.merge(orig_cols, on="original_order_id", how="left", validate="many_to_one")
    unmatched_refunds_df = refunds.loc[refunds["order_created_at_ist"].isna()].copy()
    unmatched_refund_count = int(len(unmatched_refunds_df))

    # Never silently discard unmatched records
    if unmatched_refund_count > 0:
        unmatched_refunds_df.to_parquet(CLEAN_DIR / "unmatched_refunds.parquet", index=False)

    matched_refunds = refunds.loc[refunds["order_created_at_ist"].notna()].copy()
    refund_cancelled_overlap = int(refunds["original_order_id"].isin(cancelled["order_id"]).sum())
    refund_multi_per_order = int((refunds["original_order_id"].value_counts() > 1).sum())
    refund_cust_mismatch = int((matched_refunds["customer_id"] != matched_refunds["orig_customer_id"]).sum())
    refund_store_mismatch = int((matched_refunds["store_id"] != matched_refunds["orig_store_id"]).sum())
    refund_rider_mismatch = int((matched_refunds["rider_id"] != matched_refunds["orig_rider_id"]).sum())
    refund_city_mismatch = int((matched_refunds["city"] != matched_refunds["orig_city"]).sum())
    refund_non_negative_gmv = int((matched_refunds["refund_gmv"] >= 0).sum())
    refund_exceeds_orig_gmv = int((matched_refunds["refund_gmv"].abs() > matched_refunds["orig_gmv"] + 0.01).sum())
    refund_full_count = int(((matched_refunds["refund_gmv"].abs() - matched_refunds["orig_gmv"]).abs() <= 0.01).sum())
    refund_partial_count = int((matched_refunds["refund_gmv"].abs() < matched_refunds["orig_gmv"] - 0.01).sum())

    matched_refunds["refund_lag_hours"] = (
        matched_refunds["refund_created_at_ist"] - matched_refunds["order_created_at_ist"]
    ).dt.total_seconds() / 3600.0
    refund_reclassified_night_to_day = int(
        (matched_refunds["refund_event_is_night"] & (~matched_refunds["is_night"])).sum()
    )
    refund_reclassified_day_to_night = int(
        ((~matched_refunds["refund_event_is_night"]) & matched_refunds["is_night"]).sum()
    )
    refund_reclassified_launch_boundary = int(
        (matched_refunds["refund_event_is_since_launch"] & (~matched_refunds["is_since_launch"])).sum()
    )

    refund_lag_min = float(matched_refunds["refund_lag_hours"].min())
    refund_lag_max = float(matched_refunds["refund_lag_hours"].max())
    refund_lag_median = float(matched_refunds["refund_lag_hours"].median())

    # Drop redundant orig_* verification columns after asserting exact agreement
    assert refund_cust_mismatch == 0
    assert refund_store_mismatch == 0
    assert refund_rider_mismatch == 0
    assert refund_city_mismatch == 0
    assert refund_non_negative_gmv == 0
    assert refund_exceeds_orig_gmv == 0
    assert unmatched_refund_count == 0

    refunds_out = matched_refunds.drop(
        columns=["orig_customer_id", "orig_store_id", "orig_rider_id", "orig_city", "orig_night_enabled"]
    ).reset_index(drop=True)

    # 9. Preserve ALL assigned customers (including zero-order customers)
    customers_exp = customers_raw.merge(
        exp_raw,
        on="customer_id",
        how="outer",
        validate="1:1",
        indicator=True,
    )
    if (customers_exp["_merge"] != "both").any():
        raise AssertionError("Mismatch between customers.csv and experiment_assignment.csv customer_ids.")
    customers_exp = customers_exp.drop(columns=["_merge"])
    customers_exp["signup_date"] = pd.to_datetime(customers_exp["signup_date"], format="%Y-%m-%d").dt.date
    customers_exp["assigned_at"] = pd.to_datetime(customers_exp["assigned_at"], format="%Y-%m-%d").dt.date

    deliv_cust_set = set(delivered["customer_id"].unique())
    any_event_cust_set = set(orders_clean["customer_id"].unique())
    customers_exp["has_any_order_event"] = customers_exp["customer_id"].isin(any_event_cust_set)
    customers_exp["has_any_delivered_order"] = customers_exp["customer_id"].isin(deliv_cust_set)

    # 10. Save cleaned Parquet outputs separately from raw data
    # Keep clean canonical column ordering
    delivered_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "city_raw",
        "night_enabled",
        "source_system",
        "status",
        "order_created_at_ist",
        "created_at_raw",
        "order_date_ist",
        "order_hour_ist",
        "is_night",
        "is_since_launch",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_on_time",
    ]
    cancelled_cols = [c for c in delivered_cols if c != "is_on_time"]
    refunds_cols = [
        "refund_order_id",
        "original_order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "city_raw",
        "night_enabled",
        "source_system",
        "status",
        "order_created_at_ist",
        "order_date_ist",
        "order_hour_ist",
        "is_night",
        "is_since_launch",
        "refund_created_at_ist",
        "refund_created_at_raw",
        "refund_date_ist",
        "refund_hour_ist",
        "refund_event_is_night",
        "refund_event_is_since_launch",
        "refund_lag_hours",
        "refund_gmv",
        "orig_gmv",
        "discount",
        "delivery_fee",
        "promo_code",
    ]

    delivered_out = delivered[delivered_cols].copy()
    cancelled_out = cancelled[cancelled_cols].copy()
    refunds_final = refunds_out[refunds_cols].copy()

    delivered_out.to_parquet(CLEAN_DIR / "delivered_orders.parquet", index=False)
    cancelled_out.to_parquet(CLEAN_DIR / "cancelled_orders.parquet", index=False)
    refunds_final.to_parquet(CLEAN_DIR / "refunds.parquet", index=False)
    excluded_test_orders.to_parquet(CLEAN_DIR / "excluded_test_orders.parquet", index=False)
    customers_exp.to_parquet(CLEAN_DIR / "customers_experiment.parquet", index=False)
    stores_raw.to_parquet(CLEAN_DIR / "stores.parquet", index=False)
    riders_raw.to_parquet(CLEAN_DIR / "riders.parquet", index=False)
    cost_rider_raw.to_parquet(CLEAN_DIR / "cost_rider_by_hour.parquet", index=False)

    # 11. Build audit dictionary (cleaning & validation counts ONLY; no final competition KPIs)
    audit: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_dir": str(RAW_DIR.relative_to(REPO_ROOT)),
        "clean_dir": str(CLEAN_DIR.relative_to(REPO_ROOT)),
        "definitions": {
            "timezone": IST_TZ,
            "night_rule": "order_hour_ist in {0, 1, 2, 3} (00:00 inclusive to 04:00 exclusive IST)",
            "launch_timestamp_ist": str(LAUNCH_TS_IST),
            "on_time_rule": "delivered_minutes <= promised_minutes (delivered orders only)",
            "refund_attribution": "Original delivered order IST timestamp via -R suffix linkage",
            "dedup_tie_breaker": "app over legacy_pos, canonical city string, no whitespace, then raw strings",
        },
        "raw_counts": {
            "orders_rows": raw_orders_rows,
            "unique_order_ids": raw_unique_order_ids,
            "status_counts": raw_status_counts,
            "utc_rows_legacy_pos": raw_utc_source_count,
            "utc_rows_ending_with_z": raw_utc_z_count,
            "ist_app_rows": raw_app_count,
            "city_distinct_raw": raw_city_nunique,
            "city_whitespace_padded_rows": raw_city_ws_rows,
            "city_mismatch_vs_store_raw": raw_city_mismatch_vs_store,
            "customers_rows": int(len(customers_raw)),
            "experiment_assignment_rows": int(len(exp_raw)),
            "stores_rows": int(len(stores_raw)),
            "night_enabled_stores": int(stores_raw["night_enabled"].sum()),
            "riders_rows": int(len(riders_raw)),
            "cost_rider_by_hour_rows": int(len(cost_rider_raw)),
        },
        "duplicates": {
            "exact_full_row_duplicates": raw_exact_dup_rows,
            "exact_full_row_duplicates_by_status": raw_exact_dup_by_status,
            "duplicate_order_id_rows_removed": dedup_rows_removed,
            "duplicate_order_id_unique_ids": raw_dup_order_id_unique,
            "duplicate_order_id_rows_by_status": raw_dup_by_status,
            "duplicate_order_id_rows_nontest": raw_dup_nontest_rows,
            "duplicate_order_id_rows_test": raw_dup_test_rows,
            "substantive_field_conflicts": substantive_conflicts,
            "raw_formatting_field_diffs": raw_format_diffs,
        },
        "test_orders": {
            "raw_test_rows": raw_test_rows,
            "unique_test_order_ids_excluded_after_dedup": int(len(excluded_test_orders)),
            "test_duplicate_rows_removed_in_dedup": raw_test_rows - raw_test_unique_order_ids,
            "raw_test_by_status": raw_test_by_status,
            "unique_test_by_status": {
                str(k): int(v) for k, v in excluded_test_orders["status"].value_counts().to_dict().items()
            },
            "nontest_qa_id_or_t_prefix_leaks": nontest_test_id_leak,
        },
        "after_cleaning_counts": {
            "deduped_all_rows_incl_test": int(len(orders_dedup)),
            "clean_nontest_all_events": int(len(orders_clean)),
            "delivered_orders": int(len(delivered_out)),
            "cancelled_orders": int(len(cancelled_out)),
            "refund_rows": int(len(refunds_final)),
            "excluded_test_orders_unique": int(len(excluded_test_orders)),
            "delivered_night_orders_all_time": int(delivered_out["is_night"].sum()),
            "delivered_night_orders_since_launch": int(
                (delivered_out["is_night"] & delivered_out["is_since_launch"]).sum()
            ),
            "delivered_night_orders_pre_launch": int(
                (delivered_out["is_night"] & (~delivered_out["is_since_launch"])).sum()
            ),
            "delivered_night_on_day_only_stores": int(
                (delivered_out["is_night"] & (~delivered_out["night_enabled"])).sum()
            ),
            "delivered_date_min_ist": str(delivered_out["order_date_ist"].min()),
            "delivered_date_max_ist": str(delivered_out["order_date_ist"].max()),
            "delivered_ts_min_ist": str(delivered_out["order_created_at_ist"].min()),
            "delivered_ts_max_ist": str(delivered_out["order_created_at_ist"].max()),
            "delivered_since_launch_date_min_ist": str(
                delivered_out.loc[delivered_out["is_since_launch"], "order_date_ist"].min()
            ),
            "delivered_since_launch_date_max_ist": str(
                delivered_out.loc[delivered_out["is_since_launch"], "order_date_ist"].max()
            ),
            "night_delivered_ts_min_ist": str(
                delivered_out.loc[delivered_out["is_night"], "order_created_at_ist"].min()
            ),
            "night_delivered_ts_max_ist": str(
                delivered_out.loc[delivered_out["is_night"], "order_created_at_ist"].max()
            ),
        },
        "refund_linkage": {
            "total_unique_refund_rows": int(len(refunds_final)),
            "refunds_without_r_suffix": refunds_without_r,
            "matched_to_delivered": int(len(refunds_final)),
            "unmatched_to_delivered": unmatched_refund_count,
            "overlap_with_cancelled": refund_cancelled_overlap,
            "multiple_refunds_per_order_id": refund_multi_per_order,
            "customer_mismatch": refund_cust_mismatch,
            "store_mismatch": refund_store_mismatch,
            "rider_mismatch": refund_rider_mismatch,
            "city_mismatch": refund_city_mismatch,
            "non_negative_refund_gmv": refund_non_negative_gmv,
            "refund_exceeds_orig_gmv": refund_exceeds_orig_gmv,
            "full_refunds_within_0_01": refund_full_count,
            "partial_refunds": refund_partial_count,
            "refund_lag_hours_min": refund_lag_min,
            "refund_lag_hours_median": refund_lag_median,
            "refund_lag_hours_max": refund_lag_max,
            "reclassified_event_night_to_order_day": refund_reclassified_night_to_day,
            "reclassified_event_day_to_order_night": refund_reclassified_day_to_night,
            "reclassified_event_postlaunch_to_prelaunch": refund_reclassified_launch_boundary,
        },
        "customers_experiment": {
            "total_assigned_customers": int(len(customers_exp)),
            "experiment_group_counts": {
                str(k): int(v) for k, v in customers_exp["experiment_group"].value_counts().to_dict().items()
            },
            "customers_with_zero_order_events": int((~customers_exp["has_any_order_event"]).sum()),
            "customers_with_zero_delivered_orders": int((~customers_exp["has_any_delivered_order"]).sum()),
            "signup_date_min": str(customers_exp["signup_date"].min()),
            "signup_date_max": str(customers_exp["signup_date"].max()),
            "assigned_at_unique": [str(x) for x in sorted(customers_exp["assigned_at"].unique())],
        },
    }

    # 12. Validate persisted Parquet files from disk + verify raw checksums unchanged
    checks = validate_cleaned_outputs(checksums_before, audit)
    audit["validation_checks"] = checks

    with (CLEAN_DIR / "cleaning_audit.json").open("w", encoding="utf-8") as fh:
        json.dump(audit, fh, indent=2)

    return audit


def validate_cleaned_outputs(checksums_before: dict[str, str], audit: dict[str, Any]) -> dict[str, bool]:
    """Re-read saved Parquet outputs from disk and assert every Phase 2 invariant."""
    d = pd.read_parquet(CLEAN_DIR / "delivered_orders.parquet")
    c = pd.read_parquet(CLEAN_DIR / "cancelled_orders.parquet")
    r = pd.read_parquet(CLEAN_DIR / "refunds.parquet")
    t = pd.read_parquet(CLEAN_DIR / "excluded_test_orders.parquet")
    ce = pd.read_parquet(CLEAN_DIR / "customers_experiment.parquet")
    s = pd.read_parquet(CLEAN_DIR / "stores.parquet")
    ri = pd.read_parquet(CLEAN_DIR / "riders.parquet")
    cr = pd.read_parquet(CLEAN_DIR / "cost_rider_by_hour.parquet")

    checksums_after = snapshot_raw_checksums()
    raw_unchanged = checksums_before == checksums_after

    checks: dict[str, bool] = {
        "raw_files_unchanged_sha256": raw_unchanged,
        "row_count_reconciliation": (
            audit["raw_counts"]["orders_rows"]
            == audit["duplicates"]["duplicate_order_id_rows_removed"] + len(t) + len(d) + len(c) + len(r)
        ),
        "primary_keys_unique": bool(
            d["order_id"].is_unique
            and c["order_id"].is_unique
            and r["refund_order_id"].is_unique
            and t["order_id"].is_unique
            and ce["customer_id"].is_unique
            and s["store_id"].is_unique
            and ri["rider_id"].is_unique
            and cr["hour"].is_unique
        ),
        "no_overlap_delivered_cancelled": len(set(d["order_id"]).intersection(set(c["order_id"]))) == 0,
        "all_timestamps_tz_aware_ist": bool(
            str(d["order_created_at_ist"].dt.tz) == IST_TZ
            and str(c["order_created_at_ist"].dt.tz) == IST_TZ
            and str(r["order_created_at_ist"].dt.tz) == IST_TZ
            and str(r["refund_created_at_ist"].dt.tz) == IST_TZ
        ),
        "derived_night_flag_exact": bool(
            (d["is_night"] == d["order_hour_ist"].isin([0, 1, 2, 3])).all()
            and (c["is_night"] == c["order_hour_ist"].isin([0, 1, 2, 3])).all()
            and (r["is_night"] == r["order_hour_ist"].isin([0, 1, 2, 3])).all()
        ),
        "derived_since_launch_exact": bool(
            (d["is_since_launch"] == (d["order_created_at_ist"] >= LAUNCH_TS_IST)).all()
            and (c["is_since_launch"] == (c["order_created_at_ist"] >= LAUNCH_TS_IST)).all()
            and (r["is_since_launch"] == (r["order_created_at_ist"] >= LAUNCH_TS_IST)).all()
        ),
        "delivered_is_on_time_exact_no_nulls": bool(
            d["is_on_time"].isna().sum() == 0
            and (d["is_on_time"] == (d["delivered_minutes"] <= d["promised_minutes"])).all()
        ),
        "zero_test_rows_in_clean_tables": bool(
            (d["customer_id"] != "C_TEST_QA").all()
            and (c["customer_id"] != "C_TEST_QA").all()
            and (r["customer_id"] != "C_TEST_QA").all()
            and (~d["order_id"].str.startswith("T")).all()
            and (~c["order_id"].str.startswith("T")).all()
            and (~r["refund_order_id"].str.startswith("T")).all()
        ),
        "canonical_city_matches_stores": bool(
            (d.merge(s[["store_id", "city"]], on="store_id", suffixes=("", "_s")).pipe(lambda x: x["city"] == x["city_s"])).all()
            and (c.merge(s[["store_id", "city"]], on="store_id", suffixes=("", "_s")).pipe(lambda x: x["city"] == x["city_s"])).all()
            and (r.merge(s[["store_id", "city"]], on="store_id", suffixes=("", "_s")).pipe(lambda x: x["city"] == x["city_s"])).all()
        ),
        "referential_integrity_clean_tables": bool(
            d["customer_id"].isin(ce["customer_id"]).all()
            and c["customer_id"].isin(ce["customer_id"]).all()
            and r["customer_id"].isin(ce["customer_id"]).all()
            and d["store_id"].isin(s["store_id"]).all()
            and c["store_id"].isin(s["store_id"]).all()
            and r["store_id"].isin(s["store_id"]).all()
            and d["rider_id"].isin(ri["rider_id"]).all()
            and c["rider_id"].isin(ri["rider_id"]).all()
            and r["rider_id"].isin(ri["rider_id"]).all()
        ),
        "all_refunds_linked_to_delivered": bool(r["original_order_id"].isin(d["order_id"]).all()),
        "all_assigned_customers_preserved": len(ce) == audit["raw_counts"]["experiment_assignment_rows"],
        "night_delivered_only_night_enabled_postlaunch": bool(
            d.loc[d["is_night"], "night_enabled"].all()
            and d.loc[d["is_night"], "is_since_launch"].all()
        ),
        "no_negative_gmv_in_delivered_or_cancelled": bool((d["gmv"] > 0).all() and (c["gmv"] > 0).all()),
        "all_refund_gmv_negative": bool((r["refund_gmv"] < 0).all()),
        "no_discount_gt_gmv_in_clean_orders": bool(
            (d["discount"] <= d["gmv"]).all() and (c["discount"] <= c["gmv"]).all()
        ),
    }

    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise AssertionError(f"Validation checks failed: {failed}")
    return checks


if __name__ == "__main__":
    result = clean_pipeline()
    print(json.dumps(result, indent=2))
    print("\nALL VALIDATION CHECKS PASSED:", len(result["validation_checks"]), "/", len(result["validation_checks"]))
