"""Phase 5A: Reproducible Unit Economics Pipeline (Q6 & Q7).

Project: The 00:00 IST Ledger (Zippto Night Owl)
Calculates official competition questions Q6 (Contribution Margin per order,
Night vs Day since launch) and Q7 (City-level Night Contribution Margin ranking)
directly from Phase 2 cleaned Parquet tables and official raw cost files.

Follows cost_sheet.json literally for primary metrics:
  Net revenue = 22% * (GMV - discount) + delivery_fee
  Variable costs = hourly rider cost (cost_rider_by_hour.csv) + packaging (₹7/order)
  Fixed night cost = ₹2,300 * 16 night-enabled stores * 56 nights (896 store-nights)

Reports refund-adjusted sensitivities separately without overwriting primary results.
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
OUT_PATH = REPO_ROOT / "reports" / "unit_economics.json"

IST_TZ = "Asia/Kolkata"
LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00", tz=IST_TZ)
START_DATE_POST = pd.Timestamp("2026-09-28").date()
END_DATE_POST = pd.Timestamp("2026-11-22").date()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check_no_nan_or_inf(obj: Any, path: str = "root") -> list[str]:
    bad: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            bad.extend(check_no_nan_or_inf(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bad.extend(check_no_nan_or_inf(v, f"{path}[{i}]"))
    elif obj is None:
        return bad
    elif isinstance(obj, float) and not math.isfinite(obj):
        bad.append(f"{path}={obj}")
    return bad


def run_unit_economics() -> dict[str, Any]:
    raw_cost_files = [RAW_DIR / "cost_sheet.json", RAW_DIR / "cost_rider_by_hour.csv", RAW_DIR / "orders.csv"]
    hashes_before = {p.name: sha256_file(p) for p in raw_cost_files}

    # Load official cost parameters
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    packaging_per_order = float(cost_sheet["packaging_cost_per_order"])
    night_store_cost_per_night = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
    assert len(rider_costs) == 24 and rider_costs["hour"].is_unique
    rider_costs["hour"] = rider_costs["hour"].astype("int64")
    rider_costs["rider_cost_per_order"] = rider_costs["rider_cost_per_order"].astype("float64")

    # Load cleaned data
    delivered = pd.read_parquet(CLEAN_DIR / "delivered_orders.parquet")
    refunds = pd.read_parquet(CLEAN_DIR / "refunds.parquet")
    stores = pd.read_parquet(CLEAN_DIR / "stores.parquet")
    cust_exp = pd.read_parquet(CLEAN_DIR / "customers_experiment.parquet")
    audit_p2 = json.loads((CLEAN_DIR / "cleaning_audit.json").read_text(encoding="utf-8"))

    # Verify IST, uniqueness, and scope
    assert str(delivered["order_created_at_ist"].dt.tz) == IST_TZ
    assert delivered["order_id"].is_unique
    assert refunds["original_order_id"].is_unique
    assert (delivered["status"] == "DELIVERED").all()
    assert (refunds["refund_gmv"] < 0).all()

    # Post-launch delivered orders
    df = delivered.loc[delivered["order_created_at_ist"] >= LAUNCH_TS_IST].copy()
    assert (df["is_since_launch"]).all()
    assert df["order_date_ist"].min() == START_DATE_POST
    assert df["order_date_ist"].max() == END_DATE_POST

    # Join hourly rider cost strictly by IST hour
    df = df.merge(
        rider_costs.rename(columns={"hour": "order_hour_ist"}),
        on="order_hour_ist",
        how="left",
        validate="many_to_one",
    )
    assert df["rider_cost_per_order"].isna().sum() == 0

    # Join refunds 1-to-1 by order_id (for sensitivity analyses ONLY)
    df = df.merge(
        refunds[["original_order_id", "refund_gmv"]].rename(columns={"original_order_id": "order_id"}),
        on="order_id",
        how="left",
        validate="1:1",
    )
    df["abs_refund_gmv"] = df["refund_gmv"].fillna(0.0).abs()

    # Official cost-sheet order-level economics (PRIMARY)
    df["goods_after_discount_inr"] = df["gmv"] - df["discount"]
    df["goods_margin_inr"] = gm_rate * df["goods_after_discount_inr"]
    df["net_revenue_inr"] = df["goods_margin_inr"] + df["delivery_fee"]
    df["packaging_cost_inr"] = packaging_per_order
    df["variable_cm_inr"] = df["net_revenue_inr"] - df["rider_cost_per_order"] - df["packaging_cost_inr"]

    # Refund-adjusted sensitivity columns (kept separate from primary)
    df["net_revenue_refund_22pct_inr"] = df["net_revenue_inr"] - gm_rate * df["abs_refund_gmv"]
    df["variable_cm_refund_22pct_inr"] = df["variable_cm_inr"] - gm_rate * df["abs_refund_gmv"]
    df["net_revenue_refund_100pct_inr"] = df["net_revenue_inr"] - 1.0 * df["abs_refund_gmv"]
    df["variable_cm_refund_100pct_inr"] = df["variable_cm_inr"] - 1.0 * df["abs_refund_gmv"]

    # Explicit full store-night calendar (16 night-enabled stores x 56 nights = 896 store-nights)
    post_calendar_dates = list(pd.date_range(START_DATE_POST, END_DATE_POST, freq="D").date)
    night_stores = stores.loc[stores["night_enabled"], ["store_id", "city"]].sort_values("store_id")
    sn_grid = (
        pd.MultiIndex.from_product(
            [night_stores["store_id"].tolist(), post_calendar_dates],
            names=["store_id", "order_date_ist"],
        )
        .to_frame(index=False)
        .merge(night_stores, on="store_id", how="left", validate="many_to_one")
    )
    sn_orders = (
        df.loc[df["is_night"]]
        .groupby(["store_id", "order_date_ist"], as_index=False)
        .agg(night_orders=("order_id", "count"))
    )
    sn = sn_grid.merge(sn_orders, on=["store_id", "order_date_ist"], how="left", validate="1:1")
    sn["night_orders"] = sn["night_orders"].fillna(0).astype("int64")
    sn["fixed_night_cost_inr"] = night_store_cost_per_night
    sn["is_zero_order_store_night"] = sn["night_orders"] == 0

    total_store_nights = int(len(sn))
    zero_order_store_nights = int(sn["is_zero_order_store_night"].sum())
    total_fixed_night_cost = float(sn["fixed_night_cost_inr"].sum())

    # Cross-check per-order store-night cost allocation (exact when zero-order store-nights == 0)
    sn_alloc = sn.loc[sn["night_orders"] > 0, ["store_id", "order_date_ist", "night_orders", "fixed_night_cost_inr"]].copy()
    sn_alloc["allocated_store_cost_per_order"] = sn_alloc["fixed_night_cost_inr"] / sn_alloc["night_orders"]
    night_df = df.loc[df["is_night"]].merge(
        sn_alloc[["store_id", "order_date_ist", "allocated_store_cost_per_order"]],
        on=["store_id", "order_date_ist"],
        how="left",
        validate="many_to_one",
    )
    assert night_df["allocated_store_cost_per_order"].isna().sum() == 0
    allocated_sum = float(night_df["allocated_store_cost_per_order"].sum())
    assert math.isclose(
        allocated_sum,
        float(sn.loc[sn["night_orders"] > 0, "fixed_night_cost_inr"].sum()),
        rel_tol=0.0,
        abs_tol=1e-6,
    )

    # Summarize band helper
    def summarize_band(sub: pd.DataFrame, fixed_cost_inr: float, label: str) -> dict[str, Any]:
        n = int(len(sub))
        gross_gmv = float(sub["gmv"].sum())
        discounts = float(sub["discount"].sum())
        goods_after_disc = float(sub["goods_after_discount_inr"].sum())
        goods_margin = float(sub["goods_margin_inr"].sum())
        delivery_fees = float(sub["delivery_fee"].sum())
        net_rev = float(sub["net_revenue_inr"].sum())
        rider_cost = float(sub["rider_cost_per_order"].sum())
        pkg_cost = float(sub["packaging_cost_inr"].sum())
        var_cm = float(sub["variable_cm_inr"].sum())
        total_cm = var_cm - fixed_cost_inr
        abs_ref = float(sub["abs_refund_gmv"].sum())

        cm_22 = float(sub["variable_cm_refund_22pct_inr"].sum()) - fixed_cost_inr
        cm_100 = float(sub["variable_cm_refund_100pct_inr"].sum()) - fixed_cost_inr

        return {
            "segment": label,
            "delivered_orders": n,
            "gross_gmv_inr": gross_gmv,
            "discounts_inr": discounts,
            "goods_after_discount_inr": goods_after_disc,
            "goods_margin_22pct_inr": goods_margin,
            "delivery_fee_revenue_inr": delivery_fees,
            "net_revenue_inr": net_rev,
            "rider_cost_inr": rider_cost,
            "packaging_cost_inr": pkg_cost,
            "variable_costs_total_inr": rider_cost + pkg_cost,
            "variable_cm_before_fixed_inr": var_cm,
            "fixed_night_store_cost_inr": fixed_cost_inr,
            "total_costs_inr": rider_cost + pkg_cost + fixed_cost_inr,
            "total_contribution_margin_inr": total_cm,
            "per_order": {
                "gross_gmv_inr": gross_gmv / n,
                "discount_inr": discounts / n,
                "goods_margin_22pct_inr": goods_margin / n,
                "delivery_fee_revenue_inr": delivery_fees / n,
                "net_revenue_inr": net_rev / n,
                "rider_cost_inr": rider_cost / n,
                "packaging_cost_inr": pkg_cost / n,
                "variable_cm_before_fixed_inr": var_cm / n,
                "fixed_night_store_cost_inr": fixed_cost_inr / n,
                "contribution_margin_inr": total_cm / n,
            },
            "refund_adjusted_sensitivity": {
                "refunded_gmv_inr": abs_ref,
                "margin_22pct_impact": {
                    "refund_adjustment_inr": gm_rate * abs_ref,
                    "total_contribution_margin_inr": cm_22,
                    "contribution_margin_per_order_inr": cm_22 / n,
                },
                "full_100pct_gmv_stress_test": {
                    "refund_adjustment_inr": abs_ref,
                    "total_contribution_margin_inr": cm_100,
                    "contribution_margin_per_order_inr": cm_100 / n,
                },
            },
        }

    night_summary = summarize_band(df.loc[df["is_night"]], total_fixed_night_cost, "Night (00:00-03:59 IST)")
    day_summary = summarize_band(df.loc[~df["is_night"]], 0.0, "Day (04:00-23:59 IST)")

    # Breakeven orders per store-night at current average Night variable CM/order
    var_cm_per_night_order = night_summary["per_order"]["variable_cm_before_fixed_inr"]
    breakeven_orders_per_sn = (
        night_store_cost_per_night / var_cm_per_night_order
        if var_cm_per_night_order > 0
        else None
    )

    # -----------------------------------------------------------------------
    # Q7: City-level Night Contribution Margin ranking (lowest -> highest)
    # -----------------------------------------------------------------------
    fixed_by_city = sn.groupby("city")["fixed_night_cost_inr"].sum().to_dict()
    sn_counts_by_city = sn.groupby("city").size().to_dict()
    zero_sn_by_city = sn.groupby("city")["is_zero_order_store_night"].sum().to_dict()

    city_rows: list[dict[str, Any]] = []
    for city, sub in df.loc[df["is_night"]].groupby("city"):
        city_str = str(city)
        fixed_c = float(fixed_by_city[city_str])
        row = summarize_band(sub, fixed_c, city_str)
        row["city"] = city_str
        row["eligible_store_nights"] = int(sn_counts_by_city[city_str])
        row["zero_order_store_nights"] = int(zero_sn_by_city[city_str])
        row["avg_orders_per_store_night"] = row["delivered_orders"] / row["eligible_store_nights"]
        row["cm_per_order_inr"] = row["per_order"]["contribution_margin_inr"]
        city_rows.append(row)

    city_rows.sort(key=lambda r: r["cm_per_order_inr"])
    for idx, row in enumerate(city_rows, start=1):
        row["rank_worst_to_best"] = idx

    worst_city = city_rows[0]["city"]

    # -----------------------------------------------------------------------
    # Supporting Diagnostics: Hour-tier breakdown & Night CM by experiment group
    # -----------------------------------------------------------------------
    def rider_tier_label(hr: int) -> str:
        if hr in (0, 1, 2, 3):
            return "00:00-03:59 (Night, ₹58)"
        if hr in (4, 5, 22, 23):
            return "04-05 & 22-23 (Day Shoulder, ₹42)"
        return "06:00-21:59 (Day Core, ₹34)"

    df["rider_tier"] = df["order_hour_ist"].map(rider_tier_label)
    tier_breakdown = []
    for tier, sub in df.groupby("rider_tier"):
        fixed_t = total_fixed_night_cost if "Night" in str(tier) else 0.0
        tier_breakdown.append(summarize_band(sub, fixed_t, str(tier)))
    tier_breakdown.sort(key=lambda x: x["segment"])

    # Night CM breakdown by experiment group (informational: fixed cost split proportionally to orders or equal 50/50 user pool!)
    df_grp = df.loc[df["is_night"]].merge(
        cust_exp[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    night_by_group = {}
    for grp, sub in df_grp.groupby("experiment_group"):
        n_g = int(len(sub))
        # Allocate store-night fixed cost in proportion to order share for descriptive view only
        # Also show variable CM before fixed cost (no allocation assumption!)
        share = n_g / night_summary["delivered_orders"]
        var_cm_g = float(sub["variable_cm_inr"].sum())
        night_by_group[str(grp)] = {
            "delivered_night_orders": n_g,
            "gross_gmv_inr": float(sub["gmv"].sum()),
            "goods_margin_22pct_inr": float(sub["goods_margin_inr"].sum()),
            "delivery_fee_revenue_inr": float(sub["delivery_fee"].sum()),
            "net_revenue_inr": float(sub["net_revenue_inr"].sum()),
            "rider_cost_inr": float(sub["rider_cost_per_order"].sum()),
            "packaging_cost_inr": float(sub["packaging_cost_inr"].sum()),
            "variable_cm_before_fixed_inr": var_cm_g,
            "variable_cm_per_order_inr": var_cm_g / n_g,
            "order_share_allocated_fixed_cost_inr": total_fixed_night_cost * share,
            "total_cm_with_order_share_fixed_inr": var_cm_g - total_fixed_night_cost * share,
            "cm_per_order_with_order_share_fixed_inr": (var_cm_g - total_fixed_night_cost * share) / n_g,
        }

    # Verify raw files unchanged
    hashes_after = {p.name: sha256_file(p) for p in raw_cost_files}

    # -----------------------------------------------------------------------
    # Automated Validation Checks
    # -----------------------------------------------------------------------
    results: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "timezone": IST_TZ,
        "launch_timestamp_ist": str(LAUNCH_TS_IST),
        "post_launch_date_range": [str(START_DATE_POST), str(END_DATE_POST)],
        "official_cost_parameters": cost_sheet,
        "rider_cost_tiers_inr": {
            "hours_0_to_3": 58.0,
            "hours_4_5_22_23": 42.0,
            "hours_6_to_21": 34.0,
        },
        "store_night_calendar": {
            "night_enabled_stores": int(len(night_stores)),
            "post_launch_nights": int(len(post_calendar_dates)),
            "total_eligible_store_nights": total_store_nights,
            "zero_order_store_nights": zero_order_store_nights,
            "cost_per_store_night_inr": night_store_cost_per_night,
            "total_fixed_night_cost_inr": total_fixed_night_cost,
        },
        "Q6": {
            "night": night_summary,
            "day": day_summary,
            "overall_post_launch": {
                "delivered_orders": int(len(df)),
                "total_contribution_margin_inr": (
                    night_summary["total_contribution_margin_inr"] + day_summary["total_contribution_margin_inr"]
                ),
                "contribution_margin_per_order_inr": (
                    (night_summary["total_contribution_margin_inr"] + day_summary["total_contribution_margin_inr"])
                    / len(df)
                ),
            },
            "breakeven_orders_per_store_night_current_mix": breakeven_orders_per_sn,
        },
        "Q7": {
            "worst_performing_city": worst_city,
            "worst_city_night_cm_per_order_inr": city_rows[0]["cm_per_order_inr"],
            "cities_ranked_worst_to_best": city_rows,
        },
        "supporting_diagnostics": {
            "by_rider_cost_tier": tier_breakdown,
            "night_by_experiment_group": night_by_group,
        },
    }

    bad_vals = check_no_nan_or_inf(results)

    validations = {
        "raw_files_unchanged_sha256": hashes_before == hashes_after,
        "ist_boundaries_exact": bool(
            (df["order_created_at_ist"] >= LAUNCH_TS_IST).all()
            and sorted(df.loc[df["is_night"], "order_hour_ist"].unique().tolist()) == [0, 1, 2, 3]
            and all(h >= 4 for h in df.loc[~df["is_night"], "order_hour_ist"].unique().tolist())
        ),
        "post_launch_date_range_56_days": len(post_calendar_dates) == 56,
        "no_duplicate_order_ids": bool(df["order_id"].is_unique),
        "reconciles_delivered_orders_with_phase2": len(delivered) == audit_p2["after_cleaning_counts"]["delivered_orders"],
        "hourly_rider_costs_mapped_exact": bool(
            (df.loc[df["order_hour_ist"].isin([0, 1, 2, 3]), "rider_cost_per_order"] == 58.0).all()
            and (df.loc[df["order_hour_ist"].isin([4, 5, 22, 23]), "rider_cost_per_order"] == 42.0).all()
            and (df.loc[df["order_hour_ist"].isin(range(6, 22)), "rider_cost_per_order"] == 34.0).all()
        ),
        "store_night_grid_exact_896": total_store_nights == 16 * 56 == 896,
        "fixed_night_cost_exact": math.isclose(total_fixed_night_cost, 896 * 2300.0, rel_tol=0.0, abs_tol=1e-6),
        "no_double_counted_refunds": math.isclose(
            float(df["abs_refund_gmv"].sum()),
            float(refunds.loc[refunds["order_created_at_ist"] >= LAUNCH_TS_IST, "refund_gmv"].abs().sum()),
            rel_tol=0.0,
            abs_tol=1e-6,
        ),
        "city_night_orders_reconcile_q6": sum(r["delivered_orders"] for r in city_rows) == night_summary["delivered_orders"],
        "city_night_revenue_reconcile_q6": math.isclose(
            sum(r["net_revenue_inr"] for r in city_rows),
            night_summary["net_revenue_inr"],
            rel_tol=0.0,
            abs_tol=1e-6,
        ),
        "city_night_rider_cost_reconcile_q6": math.isclose(
            sum(r["rider_cost_inr"] for r in city_rows),
            night_summary["rider_cost_inr"],
            rel_tol=0.0,
            abs_tol=1e-6,
        ),
        "city_night_pkg_cost_reconcile_q6": math.isclose(
            sum(r["packaging_cost_inr"] for r in city_rows),
            night_summary["packaging_cost_inr"],
            rel_tol=0.0,
            abs_tol=1e-6,
        ),
        "city_night_fixed_cost_reconcile_q6": math.isclose(
            sum(r["fixed_night_store_cost_inr"] for r in city_rows),
            night_summary["fixed_night_store_cost_inr"],
            rel_tol=0.0,
            abs_tol=1e-6,
        ),
        "city_night_cm_reconcile_q6": math.isclose(
            sum(r["total_contribution_margin_inr"] for r in city_rows),
            night_summary["total_contribution_margin_inr"],
            rel_tol=0.0,
            abs_tol=1e-6,
        ),
        "q7_ranking_strictly_ascending": all(
            city_rows[i]["cm_per_order_inr"] <= city_rows[i + 1]["cm_per_order_inr"]
            for i in range(len(city_rows) - 1)
        ),
        "night_plus_day_reconcile_overall": (
            night_summary["delivered_orders"] + day_summary["delivered_orders"] == len(df)
            and math.isclose(
                night_summary["total_contribution_margin_inr"] + day_summary["total_contribution_margin_inr"],
                results["Q6"]["overall_post_launch"]["total_contribution_margin_inr"],
                rel_tol=0.0,
                abs_tol=1e-6,
            )
        ),
        "no_nan_or_inf_values": len(bad_vals) == 0,
    }

    failed = [k for k, v in validations.items() if not v]
    if failed:
        raise AssertionError(f"Unit economics validations failed: {failed} | bad={bad_vals}")

    results["validations"] = validations
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    out = run_unit_economics()
    print(f"Saved unit economics results to {OUT_PATH.relative_to(REPO_ROOT)}")
    print("Validations passed:", sum(out["validations"].values()), "/", len(out["validations"]))
    print("Q6 Night CM/order:", round(out["Q6"]["night"]["per_order"]["contribution_margin_inr"], 2))
    print("Q6 Day CM/order:", round(out["Q6"]["day"]["per_order"]["contribution_margin_inr"], 2))
    print("Q7 Worst city:", out["Q7"]["worst_performing_city"], round(out["Q7"]["worst_city_night_cm_per_order_inr"], 2))
