"""Build deployment-safe aggregate reports for the interactive dashboard (M1–M5).

Reads Phase 2 cleaned Parquet tables (gitignored) and writes ONLY small,
non-PII, pre-aggregated summary files under reports/ so Streamlit Community
Cloud can power real multi-dimensional filters and drill-downs WITHOUT
publishing any raw or order-level data.

Outputs:
  - reports/dashboard_cube.csv         (week x city x hour_band x experiment_group)
  - reports/dashboard_cube_meta.json   (exact repeat rates, M4 AOV test, store-nights)
  - reports/margin_by_city_hour_band.csv (M2 exact reconciliation)
  - reports/cleaning_audit_summary.json  (M1 deployment-safe summary)
  - reports/static_fee_scenarios.json    (static-volume ₹25-fee counterfactual)
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw" / "1797833337810-zippto_night_owl_v1.1"
CLEAN_DIR = REPO_ROOT / "data" / "cleaned"
REPORTS_DIR = REPO_ROOT / "reports"

IST_TZ = "Asia/Kolkata"
LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00", tz=IST_TZ)
START_DATE_POST = pd.Timestamp("2026-09-28").date()
END_DATE_POST = pd.Timestamp("2026-11-22").date()
Z_975 = 1.959963984540054


def hour_band_label(hr: int) -> str:
    if hr in (0, 1, 2, 3):
        return "Night (00–03 IST)"
    if hr in (4, 5, 22, 23):
        return "Day Shoulder (22–23 IST)"
    return "Day Core (06–21 IST)"


def cluster_mean_diff(df_ord: pd.DataFrame, val_col: str, grp_col: str = "experiment_group", cluster_col: str = "customer_id") -> dict[str, Any]:
    """Order-level mean difference (e.g., AOV) with cluster-robust (user-level) SE via ratio/linearization."""
    t_df = df_ord.loc[df_ord[grp_col] == "free_delivery"]
    c_df = df_ord.loc[df_ord[grp_col] == "control"]

    def group_ratio_se(sub: pd.DataFrame) -> tuple[float, float, int, int]:
        g = sub.groupby(cluster_col)[val_col].agg(["sum", "count"])
        y = g["sum"].to_numpy(dtype=np.float64)
        m = g["count"].to_numpy(dtype=np.float64)
        mu = float(y.sum() / m.sum())
        n_c = len(g)
        u = y - mu * m
        # Cluster-robust variance of ratio estimator sum(y)/sum(m)
        var_mu = float((n_c / (n_c - 1)) * np.sum(u ** 2) / (m.sum() ** 2))
        return mu, var_mu, int(m.sum()), int(n_c)

    mt, vt, nt_ord, nt_usr = group_ratio_se(t_df)
    mc, vc, nc_ord, nc_usr = group_ratio_se(c_df)
    diff = mt - mc
    se = math.sqrt(vt + vc)
    z = diff / se if se > 0 else 0.0
    p_val = float(math.erfc(abs(z) / math.sqrt(2.0)))
    pct_lift = 100.0 * (mt / mc - 1.0)
    ratio = mt / mc
    se_ratio = ratio * math.sqrt(vt / (mt ** 2) + vc / (mc ** 2))
    return {
        "n_orders_treatment": nt_ord,
        "n_orders_control": nc_ord,
        "n_buyers_treatment": nt_usr,
        "n_buyers_control": nc_usr,
        "mean_treatment": mt,
        "mean_control": mc,
        "abs_diff": diff,
        "se_cluster_robust": se,
        "z_stat": z,
        "p_value_two_sided": p_val,
        "diff_ci95_low": diff - Z_975 * se,
        "diff_ci95_high": diff + Z_975 * se,
        "pct_lift": pct_lift,
        "pct_lift_delta_ci95_low": 100.0 * (ratio - Z_975 * se_ratio - 1.0),
        "pct_lift_delta_ci95_high": 100.0 * (ratio + Z_975 * se_ratio - 1.0),
    }


def repeat_rate_dict(sub: pd.DataFrame) -> dict[str, Any]:
    if len(sub) == 0:
        return {"buyers_ge1": 0, "buyers_ge2": 0, "repeat_rate_pct": None}
    cnt = sub.groupby("customer_id")["order_id"].count()
    ge1 = int(len(cnt))
    ge2 = int((cnt >= 2).sum())
    return {"buyers_ge1": ge1, "buyers_ge2": ge2, "repeat_rate_pct": (ge2 / ge1) * 100.0}


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg = float(cost_sheet["packaging_cost_per_order"])
    fixed_per_sn = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    d = pd.read_parquet(CLEAN_DIR / "delivered_orders.parquet")
    r = pd.read_parquet(CLEAN_DIR / "refunds.parquet")
    ce = pd.read_parquet(CLEAN_DIR / "customers_experiment.parquet")
    s = pd.read_parquet(CLEAN_DIR / "stores.parquet")
    audit_p2 = json.loads((CLEAN_DIR / "cleaning_audit.json").read_text(encoding="utf-8"))
    ue = json.loads((REPORTS_DIR / "unit_economics.json").read_text(encoding="utf-8"))

    # Enrich delivered orders (post-launch for cube + margin; all 16w for trend cube)
    df = d.merge(
        rider_costs.rename(columns={"hour": "order_hour_ist"}),
        on="order_hour_ist",
        how="left",
        validate="many_to_one",
    )
    df = df.merge(
        r[["original_order_id", "refund_gmv"]].rename(columns={"original_order_id": "order_id"}),
        on="order_id",
        how="left",
        validate="1:1",
    )
    df = df.merge(
        ce[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    df["abs_refund_gmv"] = df["refund_gmv"].fillna(0.0).abs()
    df["dt"] = pd.to_datetime(df["order_date_ist"])
    df["week_num"] = ((df["dt"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    df["hour_band"] = df["order_hour_ist"].map(hour_band_label)
    df["goods_margin_inr"] = gm_rate * (df["gmv"] - df["discount"])
    df["net_revenue_inr"] = df["goods_margin_inr"] + df["delivery_fee"]
    df["packaging_cost_inr"] = pkg
    df["variable_cm_inr"] = df["net_revenue_inr"] - df["rider_cost_per_order"] - df["packaging_cost_inr"]
    df["on_time_int"] = df["is_on_time"].astype("int64")
    df["has_refund_int"] = df["refund_gmv"].notna().astype("int64")

    # 1. Post-launch deployment-safe cube: (week_num x city x hour_band x experiment_group)
    post = df.loc[df["order_created_at_ist"] >= LAUNCH_TS_IST].copy()
    cube = (
        post.groupby(["week_num", "city", "hour_band", "experiment_group"], as_index=False)
        .agg(
            delivered_orders=("order_id", "count"),
            gross_gmv_inr=("gmv", "sum"),
            discounts_inr=("discount", "sum"),
            refunded_gmv_inr=("abs_refund_gmv", "sum"),
            refund_orders=("has_refund_int", "sum"),
            delivery_fee_inr=("delivery_fee", "sum"),
            goods_margin_inr=("goods_margin_inr", "sum"),
            net_revenue_inr=("net_revenue_inr", "sum"),
            rider_cost_inr=("rider_cost_per_order", "sum"),
            packaging_cost_inr=("packaging_cost_inr", "sum"),
            variable_cm_inr=("variable_cm_inr", "sum"),
            on_time_orders=("on_time_int", "sum"),
        )
        .sort_values(["week_num", "city", "hour_band", "experiment_group"])
        .reset_index(drop=True)
    )
    cube["net_gmv_inr"] = cube["gross_gmv_inr"] - cube["refunded_gmv_inr"]
    cube.to_csv(REPORTS_DIR / "dashboard_cube.csv", index=False)

    # Validate cube reconciles 100% with post-launch totals & Q6
    assert int(cube["delivered_orders"].sum()) == len(post) == 173726
    assert math.isclose(
        float(cube.loc[cube["hour_band"] == "Night (00–03 IST)", "net_revenue_inr"].sum()),
        ue["Q6"]["night"]["net_revenue_inr"],
        abs_tol=1e-4,
    )
    assert math.isclose(
        float(cube.loc[cube["hour_band"] != "Night (00–03 IST)", "net_revenue_inr"].sum()),
        ue["Q6"]["day"]["net_revenue_inr"],
        abs_tol=1e-4,
    )

    # 2. M2 exact margin build-up by (city x hour_band) post-launch
    ne_stores_by_city = s.loc[s["night_enabled"]].groupby("city")["store_id"].nunique().to_dict()
    n_nights = len(pd.date_range(START_DATE_POST, END_DATE_POST, freq="D"))
    m2 = (
        post.groupby(["city", "hour_band"], as_index=False)
        .agg(
            delivered_orders=("order_id", "count"),
            gross_gmv_inr=("gmv", "sum"),
            discounts_inr=("discount", "sum"),
            goods_margin_22pct_inr=("goods_margin_inr", "sum"),
            delivery_fee_inr=("delivery_fee", "sum"),
            net_revenue_inr=("net_revenue_inr", "sum"),
            rider_cost_inr=("rider_cost_per_order", "sum"),
            packaging_cost_inr=("packaging_cost_inr", "sum"),
            variable_cm_inr=("variable_cm_inr", "sum"),
            refunded_gmv_inr=("abs_refund_gmv", "sum"),
            on_time_orders=("on_time_int", "sum"),
        )
    )
    m2["fixed_night_store_cost_inr"] = m2.apply(
        lambda row: float(ne_stores_by_city[row["city"]] * n_nights * fixed_per_sn)
        if row["hour_band"] == "Night (00–03 IST)"
        else 0.0,
        axis=1,
    )
    m2["total_cm_inr"] = m2["variable_cm_inr"] - m2["fixed_night_store_cost_inr"]
    m2["cm_per_order_inr"] = m2["total_cm_inr"] / m2["delivered_orders"]
    m2["var_cm_per_order_inr"] = m2["variable_cm_inr"] / m2["delivered_orders"]
    m2["on_time_pct"] = 100.0 * m2["on_time_orders"] / m2["delivered_orders"]
    m2["refund_rate_pct"] = 100.0 * m2["refunded_gmv_inr"] / m2["gross_gmv_inr"]
    m2 = m2.sort_values(["city", "hour_band"]).reset_index(drop=True)
    m2.to_csv(REPORTS_DIR / "margin_by_city_hour_band.csv", index=False)

    assert int(m2["delivered_orders"].sum()) == len(post)
    assert math.isclose(
        float(m2["total_cm_inr"].sum()),
        ue["Q6"]["overall_post_launch"]["total_contribution_margin_inr"],
        abs_tol=1e-4,
    )

    # 3. Exact repeat rates by key slices + M4 cluster-robust AOV effect + refund-adj var CM/user
    post_night = post.loc[post["is_night"]].copy()
    aov_night_exp = cluster_mean_diff(post_night, "gmv")
    aov_day_exp = cluster_mean_diff(post.loc[~post["is_night"]], "gmv")

    # Refund-adjusted (-22%) Night variable CM/user (reproducible verification!)
    post_night["var_cm_ref22"] = post_night["variable_cm_inr"] - gm_rate * post_night["abs_refund_gmv"]
    u_ref = post_night.groupby("customer_id")["var_cm_ref22"].sum().rename("vcm_r22")
    eu = ce[["customer_id", "experiment_group"]].merge(u_ref, on="customer_id", how="left").fillna({"vcm_r22": 0.0})
    t_r22 = eu.loc[eu["experiment_group"] == "free_delivery", "vcm_r22"].to_numpy(dtype=np.float64)
    c_r22 = eu.loc[eu["experiment_group"] == "control", "vcm_r22"].to_numpy(dtype=np.float64)
    mt_r22, mc_r22 = float(t_r22.mean()), float(c_r22.mean())
    se_r22 = math.sqrt(float(np.var(t_r22, ddof=1)) / len(t_r22) + float(np.var(c_r22, ddof=1)) / len(c_r22))
    z_r22 = (mt_r22 - mc_r22) / se_r22
    p_r22 = float(math.erfc(abs(z_r22) / math.sqrt(2.0)))

    # Precomputed exact repeat rates (overall, by band, by city, by group, by city x band)
    repeat_slices: dict[str, Any] = {
        "overall_post_launch": repeat_rate_dict(post),
        "by_band": {
            band: repeat_rate_dict(sub)
            for band, sub in post.groupby("hour_band")
        },
        "by_city_night": {
            city: repeat_rate_dict(sub)
            for city, sub in post_night.groupby("city")
        },
        "by_city_all_bands": {
            city: repeat_rate_dict(sub)
            for city, sub in post.groupby("city")
        },
        "by_group_night": {
            grp: repeat_rate_dict(sub)
            for grp, sub in post_night.groupby("experiment_group")
        },
        "by_group_all_bands": {
            grp: repeat_rate_dict(sub)
            for grp, sub in post.groupby("experiment_group")
        },
    }

    cube_meta = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "post_launch_range_ist": [str(START_DATE_POST), str(END_DATE_POST)],
        "weeks_post_launch": list(range(9, 17)),
        "cities": sorted(post["city"].unique().tolist()),
        "hour_bands": ["Night (00–03 IST)", "Day Shoulder (22–23 IST)", "Day Core (06–21 IST)"],
        "experiment_groups": ["control", "free_delivery"],
        "eligible_store_nights_by_city": {k: int(v * n_nights) for k, v in ne_stores_by_city.items()},
        "fixed_cost_per_store_night_inr": fixed_per_sn,
        "cube_row_count": int(len(cube)),
        "cube_delivered_orders_sum": int(cube["delivered_orders"].sum()),
        "exact_repeat_rates": repeat_slices,
        "m4_supplemental_metrics": {
            "night_aov_effect_cluster_robust": aov_night_exp,
            "day_aov_effect_cluster_robust": aov_day_exp,
            "night_var_cm_ref22_per_user": {
                "mean_treatment": mt_r22,
                "mean_control": mc_r22,
                "abs_diff": mt_r22 - mc_r22,
                "se_diff": se_r22,
                "t_stat": z_r22,
                "p_value_two_sided": p_r22,
                "pct_change": 100.0 * (mt_r22 / mc_r22 - 1.0),
            },
        },
        "note": "Multi-dimensional distinct-user repeat rates cannot be summed from aggregate cube rows; exact repeat rates are precomputed for single-dimension slices above.",
    }
    (REPORTS_DIR / "dashboard_cube_meta.json").write_text(json.dumps(cube_meta, indent=2), encoding="utf-8")

    # 4. M1 deployment-safe cleaning audit summary (copied from gitignored cleaning_audit.json)
    (REPORTS_DIR / "cleaning_audit_summary.json").write_text(json.dumps(audit_p2, indent=2), encoding="utf-8")

    # 5. Verified static-volume ₹25 delivery-fee counterfactual (is_demand_forecast: false)
    static_rows = []
    for city, sub in post_night.groupby("city"):
        n_c = int(len(sub))
        fixed_c = float(ne_stores_by_city[str(city)] * n_nights * fixed_per_sn)
        hyp_net_rev = float((gm_rate * (sub["gmv"] - sub["discount"]) + 25.0).sum())
        hyp_var_cost = float((sub["rider_cost_per_order"] + pkg).sum())
        hyp_var_cm = hyp_net_rev - hyp_var_cost
        hyp_total_cm = hyp_var_cm - fixed_c
        actual_cm_po = [c["cm_per_order_inr"] for c in ue["Q7"]["cities_ranked_worst_to_best"] if c["city"] == str(city)][0]
        static_rows.append(
            {
                "city": str(city),
                "delivered_orders_unchanged": n_c,
                "avg_orders_per_store_night": n_c / (ne_stores_by_city[str(city)] * n_nights),
                "actual_official_cm_per_order_inr": float(actual_cm_po),
                "hypothetical_net_revenue_inr": hyp_net_rev,
                "hypothetical_variable_cm_inr": hyp_var_cm,
                "fixed_night_store_cost_inr": fixed_c,
                "hypothetical_total_cm_inr": hyp_total_cm,
                "hypothetical_cm_per_order_inr": hyp_total_cm / n_c,
                "hypothetical_breakeven_orders_per_sn": fixed_per_sn / (hyp_var_cm / n_c),
            }
        )
    static_rows.sort(key=lambda x: x["hypothetical_cm_per_order_inr"])
    tot_n = int(len(post_night))
    tot_fixed = float(sum(ne_stores_by_city.values()) * n_nights * fixed_per_sn)
    tot_hyp_rev = float((gm_rate * (post_night["gmv"] - post_night["discount"]) + 25.0).sum())
    tot_hyp_var_cm = tot_hyp_rev - float((post_night["rider_cost_per_order"] + pkg).sum())
    tot_hyp_cm = tot_hyp_var_cm - tot_fixed

    static_scenarios = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "is_demand_forecast": False,
        "disclaimer": (
            "Static-volume arithmetic illustration assuming unchanged observed order volume if ₹25 delivery fee "
            "applied to every Night order. This is NOT a demand forecast."
        ),
        "all_25_inr_fee": {
            "overall_night": {
                "delivered_orders_unchanged": tot_n,
                "actual_official_cm_per_order_inr": ue["Q6"]["night"]["per_order"]["contribution_margin_inr"],
                "hypothetical_total_cm_inr": tot_hyp_cm,
                "hypothetical_cm_per_order_inr": tot_hyp_cm / tot_n,
                "hypothetical_breakeven_orders_per_sn": fixed_per_sn / (tot_hyp_var_cm / tot_n),
            },
            "by_city": static_rows,
        },
    }
    (REPORTS_DIR / "static_fee_scenarios.json").write_text(json.dumps(static_scenarios, indent=2), encoding="utf-8")

    print(f"Cube rows: {len(cube)} | Sum orders: {cube['delivered_orders'].sum()} | PASS")
    print(f"M2 rows: {len(m2)} | Total CM: {m2['total_cm_inr'].sum():.2f} | PASS")
    print(f"M4 Night AOV diff: {aov_night_exp['abs_diff']:+.2f} INR ({aov_night_exp['pct_lift']:+.2f}%, p={aov_night_exp['p_value_two_sided']:.4f})")
    print(f"M4 Ref-22% VarCM/user: {mt_r22:.2f} vs {mc_r22:.2f} ({100*(mt_r22/mc_r22-1):.2f}%, p={p_r22:.2e})")
    print(f"Static ₹25 overall CM/ord: {tot_hyp_cm/tot_n:+.2f} | BE: {fixed_per_sn/(tot_hyp_var_cm/tot_n):.2f}")


if __name__ == "__main__":
    main()
