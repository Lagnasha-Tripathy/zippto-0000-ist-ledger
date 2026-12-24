"""Phase 4: Reproducible Official Business Metrics Pipeline (Non-Financial / Non-Experiment).

Project: The 00:00 IST Ledger (Zippto Night Owl)
Calculates official competition questions Q1, Q2, Q3, Q4, Q5, Q8, Q9, Q10, and Q11
from Phase 2 cleaned Parquet tables (and read-only verification on raw orders.csv
for Q10/Q11), storing full-precision numeric results in reports/business_metrics.json.

Explicitly reserves Q6, Q7 (unit economics / contribution margin) and Q12 (experiment
readout / lift) for Phase 5.

Does NOT modify raw datasets, Phase 2 cleaning logic, or Phase 3 EDA outputs.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
CLEAN_DIR = REPO_ROOT / "data" / "cleaned"
EDA_METRICS_PATH = REPO_ROOT / "reports" / "eda_metrics.json"
OUT_PATH = REPO_ROOT / "reports" / "business_metrics.json"

IST_TZ = "Asia/Kolkata"
LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00", tz=IST_TZ)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_valid_number(val: Any) -> bool:
    if isinstance(val, bool):
        return True
    if isinstance(val, (int, float)):
        return math.isfinite(float(val))
    return True


def check_no_nan_or_inf(obj: Any, path: str = "root") -> list[str]:
    bad: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            # Allow explicit null for reserved_for_phase_5 value fields only
            if k == "value" and obj.get("status") == "reserved_for_phase_5":
                continue
            bad.extend(check_no_nan_or_inf(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bad.extend(check_no_nan_or_inf(v, f"{path}[{i}]"))
    elif obj is None:
        bad.append(f"{path}=None")
    elif isinstance(obj, float) and not math.isfinite(obj):
        bad.append(f"{path}={obj}")
    return bad


def compute_business_metrics() -> dict[str, Any]:
    raw_orders_path = RAW_DIR / "orders.csv"
    raw_hash_before = sha256_file(raw_orders_path)

    # Load Phase 2 audit, Phase 3 EDA summary, and cleaned Parquet tables
    audit_p2 = json.loads((CLEAN_DIR / "cleaning_audit.json").read_text(encoding="utf-8"))
    eda_p3 = json.loads(EDA_METRICS_PATH.read_text(encoding="utf-8"))

    delivered = pd.read_parquet(CLEAN_DIR / "delivered_orders.parquet")
    cancelled = pd.read_parquet(CLEAN_DIR / "cancelled_orders.parquet")
    refunds = pd.read_parquet(CLEAN_DIR / "refunds.parquet")
    customers_exp = pd.read_parquet(CLEAN_DIR / "customers_experiment.parquet")
    excluded_test = pd.read_parquet(CLEAN_DIR / "excluded_test_orders.parquet")

    # Read-only verification on raw orders.csv (all columns for exact full-row duplicate check)
    raw_orders = pd.read_csv(raw_orders_path, low_memory=False)
    raw_hash_after = sha256_file(raw_orders_path)
    if raw_hash_before != raw_hash_after:
        raise AssertionError("Raw orders.csv SHA-256 changed during read-only inspection!")

    # Core IST & deduplication checks before computing metrics
    assert str(delivered["order_created_at_ist"].dt.tz) == IST_TZ
    assert str(refunds["order_created_at_ist"].dt.tz) == IST_TZ
    assert str(refunds["refund_created_at_ist"].dt.tz) == IST_TZ
    assert delivered["order_id"].is_unique
    assert refunds["refund_order_id"].is_unique
    assert refunds["original_order_id"].is_unique
    assert (delivered["status"] == "DELIVERED").all()
    assert (refunds["refund_gmv"] < 0).all()

    # Recompute exact scope filters from authoritative IST timestamp
    deliv_since_launch = delivered.loc[delivered["order_created_at_ist"] >= LAUNCH_TS_IST].copy()
    deliv_night = deliv_since_launch.loc[deliv_since_launch["order_hour_ist"].isin([0, 1, 2, 3])].copy()
    deliv_day = deliv_since_launch.loc[~deliv_since_launch["order_hour_ist"].isin([0, 1, 2, 3])].copy()

    # Confirm precomputed Phase 2 flags agree 100%
    assert (deliv_since_launch["is_since_launch"]).all()
    assert (deliv_night["is_night"]).all()
    assert (~deliv_day["is_night"]).all()
    assert len(deliv_night) + len(deliv_day) == len(deliv_since_launch)

    # Order-level refund join (no duplication — original_order_id is unique in refunds!)
    order_refunds = deliv_since_launch[["order_id", "city", "is_night", "gmv"]].merge(
        refunds[["original_order_id", "refund_gmv"]],
        left_on="order_id",
        right_on="original_order_id",
        how="left",
        validate="1:1",
    )
    assert len(order_refunds) == len(deliv_since_launch)
    order_refunds["signed_refund_gmv"] = order_refunds["refund_gmv"].fillna(0.0)
    order_refunds["abs_refund_gmv"] = order_refunds["signed_refund_gmv"].abs()
    order_refunds["net_gmv"] = order_refunds["gmv"] + order_refunds["signed_refund_gmv"]
    order_refunds["has_refund"] = order_refunds["refund_gmv"].notna()

    # Also verify parent-order filtered refunds table agrees 100%
    ref_since_launch_parent = refunds.loc[refunds["order_created_at_ist"] >= LAUNCH_TS_IST].copy()
    ref_since_launch_event = refunds.loc[refunds["refund_created_at_ist"] >= LAUNCH_TS_IST].copy()
    assert math.isclose(
        float(order_refunds["abs_refund_gmv"].sum()),
        float(ref_since_launch_parent["refund_gmv"].abs().sum()),
        rel_tol=0.0,
        abs_tol=1e-6,
    )

    # -----------------------------------------------------------------------
    # Q1: Delivered orders after cleaning (all 16 weeks)
    # -----------------------------------------------------------------------
    q1_delivered_orders = int(delivered["order_id"].nunique())

    # -----------------------------------------------------------------------
    # Q2: Net GMV (GMV minus refunds) by city since launch, ranked
    # -----------------------------------------------------------------------
    q2_city_df = (
        order_refunds.groupby("city", as_index=False)
        .agg(
            delivered_orders=("order_id", "count"),
            gross_gmv_inr=("gmv", "sum"),
            refunded_gmv_inr=("abs_refund_gmv", "sum"),
            signed_refund_gmv_inr=("signed_refund_gmv", "sum"),
            net_gmv_inr=("net_gmv", "sum"),
            refund_order_count=("has_refund", "sum"),
        )
        .sort_values("net_gmv_inr", ascending=False)
        .reset_index(drop=True)
    )
    q2_city_df["rank"] = q2_city_df.index + 1

    # Verify zero double-subtraction per city
    for _, row in q2_city_df.iterrows():
        assert math.isclose(
            float(row["gross_gmv_inr"]) - float(row["refunded_gmv_inr"]),
            float(row["net_gmv_inr"]),
            rel_tol=0.0,
            abs_tol=1e-6,
        )
        assert math.isclose(
            float(row["gross_gmv_inr"]) + float(row["signed_refund_gmv_inr"]),
            float(row["net_gmv_inr"]),
            rel_tol=0.0,
            abs_tol=1e-6,
        )

    # Sensitivity: event-time refund attribution (using refund_created_at_ist >= launch)
    evt_ref_by_city = (
        ref_since_launch_event.groupby("city")["refund_gmv"].apply(lambda s: float(s.abs().sum())).to_dict()
    )
    q2_sensitivity_event_time = []
    for _, row in q2_city_df.iterrows():
        city = str(row["city"])
        evt_ref = float(evt_ref_by_city.get(city, 0.0))
        q2_sensitivity_event_time.append(
            {
                "city": city,
                "gross_gmv_inr": float(row["gross_gmv_inr"]),
                "event_time_refunded_gmv_inr": evt_ref,
                "event_time_net_gmv_inr": float(row["gross_gmv_inr"]) - evt_ref,
                "diff_vs_primary_inr": (float(row["gross_gmv_inr"]) - evt_ref) - float(row["net_gmv_inr"]),
            }
        )
    q2_sensitivity_event_time = sorted(q2_sensitivity_event_time, key=lambda x: x["event_time_net_gmv_inr"], reverse=True)
    for idx, item in enumerate(q2_sensitivity_event_time, start=1):
        item["rank"] = idx

    q2_overall = {
        "delivered_orders": int(q2_city_df["delivered_orders"].sum()),
        "gross_gmv_inr": float(q2_city_df["gross_gmv_inr"].sum()),
        "refunded_gmv_inr": float(q2_city_df["refunded_gmv_inr"].sum()),
        "net_gmv_inr": float(q2_city_df["net_gmv_inr"].sum()),
        "refund_order_count": int(q2_city_df["refund_order_count"].sum()),
    }

    # -----------------------------------------------------------------------
    # Q3: Share of orders since launch that are night orders (%)
    # -----------------------------------------------------------------------
    q3_total_post = int(len(deliv_since_launch))
    q3_night_orders = int(len(deliv_night))
    q3_day_orders = int(len(deliv_day))
    q3_night_share_pct = (q3_night_orders / q3_total_post) * 100.0
    q3_day_share_pct = (q3_day_orders / q3_total_post) * 100.0

    # -----------------------------------------------------------------------
    # Q4: Average order value (GMV) of night and day orders since launch
    # -----------------------------------------------------------------------
    q4_night_gross_gmv = float(deliv_night["gmv"].sum())
    q4_day_gross_gmv = float(deliv_day["gmv"].sum())
    q4_night_aov = q4_night_gross_gmv / q3_night_orders
    q4_day_aov = q4_day_gross_gmv / q3_day_orders
    q4_overall_aov = float(deliv_since_launch["gmv"].sum()) / q3_total_post

    # -----------------------------------------------------------------------
    # Q5: On-time % (delivered within promised minutes) since launch
    # -----------------------------------------------------------------------
    q5_night_on_time = int((deliv_night["delivered_minutes"] <= deliv_night["promised_minutes"]).sum())
    q5_night_late = int((deliv_night["delivered_minutes"] > deliv_night["promised_minutes"]).sum())
    q5_night_exact_boundary = int((deliv_night["delivered_minutes"] == deliv_night["promised_minutes"]).sum())
    q5_day_on_time = int((deliv_day["delivered_minutes"] <= deliv_day["promised_minutes"]).sum())
    q5_day_late = int((deliv_day["delivered_minutes"] > deliv_day["promised_minutes"]).sum())
    q5_day_exact_boundary = int((deliv_day["delivered_minutes"] == deliv_day["promised_minutes"]).sum())

    # Confirm Phase 2 is_on_time column matches identically
    assert q5_night_on_time == int(deliv_night["is_on_time"].sum())
    assert q5_day_on_time == int(deliv_day["is_on_time"].sum())

    q5_night_pct = (q5_night_on_time / q3_night_orders) * 100.0
    q5_day_pct = (q5_day_on_time / q3_day_orders) * 100.0
    q5_night_strict_lt_pct = ((q5_night_on_time - q5_night_exact_boundary) / q3_night_orders) * 100.0
    q5_day_strict_lt_pct = ((q5_day_on_time - q5_day_exact_boundary) / q3_day_orders) * 100.0

    # -----------------------------------------------------------------------
    # Q8: Night repeat rate (>=2 night orders among >=1 night-order customers)
    # -----------------------------------------------------------------------
    night_cust_counts = deliv_night.groupby("customer_id")["order_id"].count()
    q8_customers_ge1 = int(len(night_cust_counts))
    q8_customers_ge2 = int((night_cust_counts >= 2).sum())
    q8_customers_eq1 = int((night_cust_counts == 1).sum())
    q8_repeat_rate_pct = (q8_customers_ge2 / q8_customers_ge1) * 100.0

    # -----------------------------------------------------------------------
    # Q9: Refund rate (refunded GMV as % of GMV) for night and day since launch
    # -----------------------------------------------------------------------
    night_or = order_refunds.loc[order_refunds["is_night"]]
    day_or = order_refunds.loc[~order_refunds["is_night"]]

    q9_night_refund_gmv = float(night_or["abs_refund_gmv"].sum())
    q9_day_refund_gmv = float(day_or["abs_refund_gmv"].sum())
    q9_night_refund_count = int(night_or["has_refund"].sum())
    q9_day_refund_count = int(day_or["has_refund"].sum())

    q9_night_refund_rate_pct = (q9_night_refund_gmv / q4_night_gross_gmv) * 100.0
    q9_day_refund_rate_pct = (q9_day_refund_gmv / q4_day_gross_gmv) * 100.0
    q9_overall_refund_rate_pct = ((q9_night_refund_gmv + q9_day_refund_gmv) / (q4_night_gross_gmv + q4_day_gross_gmv)) * 100.0

    # Secondary informational order-count refund share
    q9_night_refund_order_share_pct = (q9_night_refund_count / q3_night_orders) * 100.0
    q9_day_refund_order_share_pct = (q9_day_refund_count / q3_day_orders) * 100.0

    # Sensitivity: event-time refund attribution (refund_created_at_ist >= launch, refund_hour_ist in {0..3})
    evt_night_ref_gmv = float(
        ref_since_launch_event.loc[ref_since_launch_event["refund_event_is_night"], "refund_gmv"].abs().sum()
    )
    evt_day_ref_gmv = float(
        ref_since_launch_event.loc[~ref_since_launch_event["refund_event_is_night"], "refund_gmv"].abs().sum()
    )
    evt_night_ref_cnt = int(ref_since_launch_event["refund_event_is_night"].sum())
    evt_day_ref_cnt = int((~ref_since_launch_event["refund_event_is_night"]).sum())
    q9_sensitivity_event_time = {
        "night_refund_count": evt_night_ref_cnt,
        "night_refunded_gmv_inr": evt_night_ref_gmv,
        "night_refund_rate_pct": (evt_night_ref_gmv / q4_night_gross_gmv) * 100.0,
        "day_refund_count": evt_day_ref_cnt,
        "day_refunded_gmv_inr": evt_day_ref_gmv,
        "day_refund_rate_pct": (evt_day_ref_gmv / q4_day_gross_gmv) * 100.0,
    }

    # -----------------------------------------------------------------------
    # Q10: Duplicate order rows removed (explicitly distinguish 3,702 vs 3,685)
    # -----------------------------------------------------------------------
    q10_total_dup_removed = int(raw_orders.duplicated(subset=["order_id"]).sum())
    q10_nontest_dup_removed = int(raw_orders.loc[~raw_orders["is_test"]].duplicated(subset=["order_id"]).sum())
    q10_test_dup_removed = int(raw_orders.loc[raw_orders["is_test"]].duplicated(subset=["order_id"]).sum())
    q10_exact_row_dups = int(raw_orders.duplicated().sum())
    q10_by_status = {
        str(k): int(v)
        for k, v in raw_orders.loc[raw_orders.duplicated(subset=["order_id"])]
        .groupby("status")
        .size()
        .to_dict()
        .items()
    }

    # -----------------------------------------------------------------------
    # Q11: Raw rows with timestamps stamped in UTC
    # -----------------------------------------------------------------------
    q11_utc_z_count = int(raw_orders["created_at"].astype(str).str.endswith("Z").sum())
    q11_legacy_pos_count = int((raw_orders["source_system"] == "legacy_pos").sum())
    q11_app_ist_count = int((raw_orders["source_system"] == "app").sum())
    assert q11_utc_z_count == q11_legacy_pos_count
    q11_utc_by_status = {
        str(k): int(v)
        for k, v in raw_orders.loc[raw_orders["source_system"] == "legacy_pos"]
        .groupby("status")
        .size()
        .to_dict()
        .items()
    }
    q11_utc_test_rows = int(((raw_orders["source_system"] == "legacy_pos") & raw_orders["is_test"]).sum())

    # Assemble structured full-precision payload
    results: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "timezone": IST_TZ,
        "launch_timestamp_ist": str(LAUNCH_TS_IST),
        "raw_orders_sha256": raw_hash_after,
        "completed_questions": ["Q1", "Q2", "Q3", "Q4", "Q5", "Q8", "Q9", "Q10", "Q11"],
        "reserved_for_phase_5": ["Q6", "Q7", "Q12"],
        "questions": {
            "Q1": {
                "status": "completed",
                "question": "How many delivered orders are there after cleaning (all 16 weeks)?",
                "scope": "2026-08-03 to 2026-11-22 IST (all 16 weeks), cleaned delivered orders (deduplicated, non-test)",
                "unit": "orders",
                "delivered_orders": q1_delivered_orders,
                "date_min_ist": str(delivered["order_date_ist"].min()),
                "date_max_ist": str(delivered["order_date_ist"].max()),
            },
            "Q2": {
                "status": "completed",
                "question": "What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.",
                "scope": ">= 2026-09-28 00:00:00+05:30 IST, delivered orders with refunds linked via -R and attributed to parent order timestamp",
                "unit": "INR",
                "formula": "net_gmv = sum(delivered.gmv) + sum(refunds.refund_gmv) = sum(delivered.gmv) - sum(abs(refunds.refund_gmv))",
                "by_city_ranked": q2_city_df.to_dict(orient="records"),
                "overall": q2_overall,
                "sensitivity_event_time_refund_attribution": q2_sensitivity_event_time,
            },
            "Q3": {
                "status": "completed",
                "question": "What share of orders since launch are night orders (%)?",
                "scope": ">= 2026-09-28 00:00:00+05:30 IST, cleaned delivered orders",
                "unit": "percent",
                "formula": "100 * night_delivered_orders / total_delivered_orders_since_launch",
                "night_orders": q3_night_orders,
                "day_orders": q3_day_orders,
                "total_orders_since_launch": q3_total_post,
                "night_share_pct": q3_night_share_pct,
                "day_share_pct": q3_day_share_pct,
            },
            "Q4": {
                "status": "completed",
                "question": "What is the average order value (GMV) of night orders and of day orders since launch?",
                "scope": ">= 2026-09-28 00:00:00+05:30 IST, cleaned delivered orders (gross GMV before discounts & refunds)",
                "unit": "INR",
                "formula": "sum(delivered.gmv) / count(delivered.order_id)",
                "night": {
                    "orders": q3_night_orders,
                    "gross_gmv_inr": q4_night_gross_gmv,
                    "aov_gross_gmv_inr": q4_night_aov,
                },
                "day": {
                    "orders": q3_day_orders,
                    "gross_gmv_inr": q4_day_gross_gmv,
                    "aov_gross_gmv_inr": q4_day_aov,
                },
                "overall_since_launch_aov_gross_gmv_inr": q4_overall_aov,
            },
            "Q5": {
                "status": "completed",
                "question": "What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?",
                "scope": ">= 2026-09-28 00:00:00+05:30 IST, cleaned delivered orders",
                "unit": "percent",
                "formula": "100 * count(delivered_minutes <= promised_minutes) / count(order_id)",
                "night": {
                    "promised_minutes": 15,
                    "orders": q3_night_orders,
                    "on_time_orders": q5_night_on_time,
                    "late_orders": q5_night_late,
                    "exact_boundary_orders": q5_night_exact_boundary,
                    "on_time_pct": q5_night_pct,
                    "sensitivity_strict_lt_pct": q5_night_strict_lt_pct,
                },
                "day": {
                    "promised_minutes": 10,
                    "orders": q3_day_orders,
                    "on_time_orders": q5_day_on_time,
                    "late_orders": q5_day_late,
                    "exact_boundary_orders": q5_day_exact_boundary,
                    "on_time_pct": q5_day_pct,
                    "sensitivity_strict_lt_pct": q5_day_strict_lt_pct,
                },
            },
            "Q6": {
                "status": "reserved_for_phase_5",
                "question": "What is the contribution margin per order for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?",
                "value": None,
                "reason": "Requires unit economics & cost allocation modeling reserved for Phase 5.",
            },
            "Q7": {
                "status": "reserved_for_phase_5",
                "question": "Which city has the most negative contribution margin per night order?",
                "value": None,
                "reason": "Requires city-level unit economics & fixed night store cost allocation reserved for Phase 5.",
            },
            "Q8": {
                "status": "completed",
                "question": "What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?",
                "scope": ">= 2026-09-28 00:00:00+05:30 IST, cleaned delivered night orders (00:00-03:59 IST)",
                "unit": "percent",
                "formula": "100 * count(customers with >=2 night orders) / count(customers with >=1 night order)",
                "customers_with_ge1_night_order": q8_customers_ge1,
                "customers_with_eq1_night_order": q8_customers_eq1,
                "customers_with_ge2_night_orders": q8_customers_ge2,
                "night_repeat_rate_pct": q8_repeat_rate_pct,
            },
            "Q9": {
                "status": "completed",
                "question": "What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?",
                "scope": ">= 2026-09-28 00:00:00+05:30 IST, delivered orders with refunds linked via -R and attributed to parent order timestamp",
                "unit": "percent",
                "formula": "100 * sum(abs(refunds.refund_gmv)) / sum(delivered.gmv)",
                "night": {
                    "gross_gmv_inr": q4_night_gross_gmv,
                    "refunded_gmv_inr": q9_night_refund_gmv,
                    "refund_rate_pct": q9_night_refund_rate_pct,
                    "refund_order_count": q9_night_refund_count,
                    "secondary_refund_order_share_pct": q9_night_refund_order_share_pct,
                },
                "day": {
                    "gross_gmv_inr": q4_day_gross_gmv,
                    "refunded_gmv_inr": q9_day_refund_gmv,
                    "refund_rate_pct": q9_day_refund_rate_pct,
                    "refund_order_count": q9_day_refund_count,
                    "secondary_refund_order_share_pct": q9_day_refund_order_share_pct,
                },
                "overall_since_launch_refund_rate_pct": q9_overall_refund_rate_pct,
                "sensitivity_event_time_refund_attribution": q9_sensitivity_event_time,
            },
            "Q10": {
                "status": "completed",
                "question": "How many duplicate order rows did you remove?",
                "scope": "Raw orders.csv (340,249 rows) deduplicated on order_id",
                "unit": "rows",
                "primary_total_duplicate_order_id_rows_removed": q10_total_dup_removed,
                "nontest_duplicate_order_id_rows_removed": q10_nontest_dup_removed,
                "test_duplicate_order_id_rows_removed": q10_test_dup_removed,
                "exact_full_row_duplicates_subset": q10_exact_row_dups,
                "cross_format_or_city_variant_duplicates": q10_total_dup_removed - q10_exact_row_dups,
                "by_status": q10_by_status,
                "ambiguity_note": "Primary reports 3,702 total duplicate order_id rows removed (including 17 test duplicate rows); 3,685 non-test duplicates reported alongside.",
            },
            "Q11": {
                "status": "completed",
                "question": "How many raw rows have timestamps stamped in UTC?",
                "scope": "Raw orders.csv (340,249 rows, including duplicates, cancelled, refunded, and test rows)",
                "unit": "rows",
                "raw_utc_rows_ending_with_z": q11_utc_z_count,
                "raw_utc_rows_legacy_pos": q11_legacy_pos_count,
                "raw_ist_rows_app": q11_app_ist_count,
                "raw_total_rows": int(len(raw_orders)),
                "raw_utc_by_status": q11_utc_by_status,
                "raw_utc_test_rows": q11_utc_test_rows,
            },
            "Q12": {
                "status": "reserved_for_phase_5",
                "question": "Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?",
                "value": None,
                "reason": "Requires statistical experiment readout, confidence intervals, and covariate-adjusted sensitivity analysis reserved for Phase 5.",
            },
        },
        "experiment_population_preserved": {
            "total_assigned_customers": int(len(customers_exp)),
            "group_counts": {str(k): int(v) for k, v in customers_exp["experiment_group"].value_counts().to_dict().items()},
            "zero_delivered_all_16w_customers": int((~customers_exp["has_any_delivered_order"]).sum()),
        },
    }

    # -----------------------------------------------------------------------
    # Automated Validation Checks
    # -----------------------------------------------------------------------
    bad_vals = check_no_nan_or_inf(results["questions"])

    validations: dict[str, bool] = {
        "raw_orders_unchanged_sha256": raw_hash_before == raw_hash_after,
        "reconciles_q1_with_phase2_and_phase3": (
            q1_delivered_orders
            == audit_p2["after_cleaning_counts"]["delivered_orders"]
            == eda_p3["overview"]["delivered_total"]
        ),
        "reconciles_q3_counts_with_phase3": (
            q3_total_post == eda_p3["overview"]["delivered_post_launch"]
            and q3_night_orders == eda_p3["overview"]["delivered_post_launch_night"]
            and q3_day_orders == eda_p3["overview"]["delivered_post_launch_day"]
        ),
        "reconciles_q10_with_phase2": (
            q10_total_dup_removed == audit_p2["duplicates"]["duplicate_order_id_rows_removed"]
            and q10_nontest_dup_removed == audit_p2["duplicates"]["duplicate_order_id_rows_nontest"]
            and q10_test_dup_removed == audit_p2["duplicates"]["duplicate_order_id_rows_test"]
            and q10_exact_row_dups == audit_p2["duplicates"]["exact_full_row_duplicates"]
            and q10_nontest_dup_removed + q10_test_dup_removed == q10_total_dup_removed
        ),
        "reconciles_q11_with_phase2": (
            q11_utc_z_count
            == q11_legacy_pos_count
            == audit_p2["raw_counts"]["utc_rows_legacy_pos"]
            == audit_p2["raw_counts"]["utc_rows_ending_with_z"]
            and q11_utc_z_count + q11_app_ist_count == int(len(raw_orders))
        ),
        "reconciles_assigned_users_preserved": (
            len(customers_exp)
            == audit_p2["customers_experiment"]["total_assigned_customers"]
            == eda_p3["overview"]["customers_total"]
        ),
        "ist_boundaries_exact": bool(
            (deliv_since_launch["order_created_at_ist"] >= LAUNCH_TS_IST).all()
            and (delivered.loc[~delivered["is_since_launch"], "order_created_at_ist"] < LAUNCH_TS_IST).all()
            and sorted(deliv_night["order_hour_ist"].unique().tolist()) == [0, 1, 2, 3]
            and all(h >= 4 for h in deliv_day["order_hour_ist"].unique().tolist())
        ),
        "question_date_ranges_exact": (
            str(delivered["order_date_ist"].min()) == "2026-08-03"
            and str(delivered["order_date_ist"].max()) == "2026-11-22"
            and str(deliv_since_launch["order_date_ist"].min()) == "2026-09-28"
            and str(deliv_since_launch["order_date_ist"].max()) == "2026-11-22"
        ),
        "no_duplicate_order_or_refund_ids": bool(
            delivered["order_id"].is_unique
            and cancelled["order_id"].is_unique
            and refunds["refund_order_id"].is_unique
            and refunds["original_order_id"].is_unique
            and excluded_test["order_id"].is_unique
        ),
        "refund_attribution_exact_no_double_subtraction": (
            math.isclose(
                q2_overall["gross_gmv_inr"] - q2_overall["refunded_gmv_inr"],
                q2_overall["net_gmv_inr"],
                rel_tol=0.0,
                abs_tol=1e-6,
            )
            and math.isclose(
                q2_overall["refunded_gmv_inr"],
                q9_night_refund_gmv + q9_day_refund_gmv,
                rel_tol=0.0,
                abs_tol=1e-6,
            )
            and q2_overall["refund_order_count"] == q9_night_refund_count + q9_day_refund_count == len(ref_since_launch_parent)
        ),
        "city_totals_reconcile_with_overall": (
            int(q2_city_df["delivered_orders"].sum()) == q3_total_post
            and math.isclose(float(q2_city_df["gross_gmv_inr"].sum()), q4_night_gross_gmv + q4_day_gross_gmv, rel_tol=0.0, abs_tol=1e-6)
            and math.isclose(float(q2_city_df["net_gmv_inr"].sum()), q2_overall["net_gmv_inr"], rel_tol=0.0, abs_tol=1e-6)
            and list(q2_city_df["rank"]) == [1, 2, 3, 4]
        ),
        "night_plus_day_reconcile_overall": (
            q3_night_orders + q3_day_orders == q3_total_post
            and math.isclose(q3_night_share_pct + q3_day_share_pct, 100.0, rel_tol=0.0, abs_tol=1e-9)
            and q5_night_on_time + q5_night_late == q3_night_orders
            and q5_day_on_time + q5_day_late == q3_day_orders
            and q8_customers_eq1 + q8_customers_ge2 == q8_customers_ge1
        ),
        "q8_denominator_matches_phase3_buckets": (
            q8_customers_ge1 == sum(eda_p3["customer_behaviour"]["post_launch_night_freq_buckets"].values())
            and q8_customers_eq1 == eda_p3["customer_behaviour"]["post_launch_night_freq_buckets"]["1"]
        ),
        "no_missing_or_invalid_metric_values": len(bad_vals) == 0,
        "reserved_questions_have_null_value": (
            results["questions"]["Q6"]["value"] is None
            and results["questions"]["Q7"]["value"] is None
            and results["questions"]["Q12"]["value"] is None
        ),
    }

    failed = [k for k, v in validations.items() if not v]
    if failed:
        raise AssertionError(f"Phase 4 validations failed: {failed} | bad_vals={bad_vals}")

    results["validations"] = validations

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    out = compute_business_metrics()
    print(f"Saved full-precision business metrics to {OUT_PATH.relative_to(REPO_ROOT)}")
    print("Validations passed:", sum(out["validations"].values()), "/", len(out["validations"]))
    print(json.dumps(out, indent=2))
