"""Phase 5B: Reproducible Experiment Analysis Pipeline (Q12).

Project: The 00:00 IST Ledger (Zippto Night Owl)
Calculates official competition question Q12 using Intention-to-Treat (ITT)
across ALL 42,000 assigned customers (including zero-order customers).

Includes:
- Exact lift: 100 * (treatment_orders_per_user / control_orders_per_user - 1)
- Sample Ratio Mismatch (SRM) check and baseline balance checks
- User-level Welch t-test & 95% CIs (accounts for multiple orders per user)
- Delta-method and deterministic user-level bootstrap (B=2,000) 95% CIs for % lift
- Pre-treatment covariate-adjusted sensitivity (OLS with White HC1 robust SEs)
- Novelty-effect trend (Weeks 9-16), city-level lift, and daytime spillover check
- Night GMV & variable CM per assigned user (no profit claim from lift alone!)

Uses only NumPy, Pandas, and Python stdlib (zero unapproved packages).
Does NOT modify raw datasets, Phase 2 cleaning logic, or Phase 3 EDA outputs.
"""

from __future__ import annotations

import hashlib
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
OUT_PATH = REPO_ROOT / "reports" / "experiment_results.json"

IST_TZ = "Asia/Kolkata"
LAUNCH_TS_IST = pd.Timestamp("2026-09-28 00:00:00", tz=IST_TZ)
Z_975 = 1.959963984540054  # Exact standard normal 97.5th percentile


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def chi2_df3_sf(x: float) -> float:
    if x <= 0:
        return 1.0
    return float(math.erfc(math.sqrt(x / 2.0)) + math.sqrt(2.0 * x / math.pi) * math.exp(-x / 2.0))


def normal_two_sided_p(z: float) -> float:
    return float(math.erfc(abs(z) / math.sqrt(2.0)))


def welch_diff_stats(t_vals: np.ndarray, c_vals: np.ndarray) -> dict[str, float]:
    n_t, n_c = len(t_vals), len(c_vals)
    m_t, m_c = float(np.mean(t_vals)), float(np.mean(c_vals))
    v_t, v_c = float(np.var(t_vals, ddof=1)), float(np.var(c_vals, ddof=1))
    diff = m_t - m_c
    se = math.sqrt(v_t / n_t + v_c / n_c)
    df_num = (v_t / n_t + v_c / n_c) ** 2
    df_den = ((v_t / n_t) ** 2) / (n_t - 1) + ((v_c / n_c) ** 2) / (n_c - 1)
    df_welch = df_num / df_den if df_den > 0 else float(n_t + n_c - 2)
    t_stat = diff / se if se > 0 else 0.0
    p_val = normal_two_sided_p(t_stat)
    ci_lo = diff - Z_975 * se
    ci_hi = diff + Z_975 * se

    # Delta-method CI for % lift = 100 * (m_t / m_c - 1)
    if m_c > 0 and m_t > 0:
        ratio = m_t / m_c
        lift_pct = 100.0 * (ratio - 1.0)
        se_ratio = ratio * math.sqrt(v_t / (n_t * (m_t ** 2)) + v_c / (n_c * (m_c ** 2)))
        lift_ci_lo = 100.0 * (ratio - Z_975 * se_ratio - 1.0)
        lift_ci_hi = 100.0 * (ratio + Z_975 * se_ratio - 1.0)
    else:
        lift_pct = 0.0 if m_c > 0 else float("nan")
        lift_ci_lo = float("nan")
        lift_ci_hi = float("nan")

    return {
        "n_treatment": int(n_t),
        "n_control": int(n_c),
        "mean_treatment": m_t,
        "mean_control": m_c,
        "var_treatment": v_t,
        "var_control": v_c,
        "abs_diff": diff,
        "se_diff": se,
        "welch_df": df_welch,
        "t_stat": t_stat,
        "p_value_two_sided": p_val,
        "diff_ci95_low": ci_lo,
        "diff_ci95_high": ci_hi,
        "pct_lift": lift_pct,
        "pct_lift_delta_ci95_low": lift_ci_lo,
        "pct_lift_delta_ci95_high": lift_ci_hi,
    }


def ols_hc1(y: np.ndarray, X: np.ndarray, col_names: list[str]) -> dict[str, dict[str, float]]:
    """Pure-NumPy OLS with White HC1 heteroskedasticity-robust standard errors."""
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ (X.T @ y)
    resid = y - X @ beta
    meat = (X * (resid[:, None] ** 2)).T @ X
    hc1_scale = n / (n - k)
    cov = hc1_scale * (xtx_inv @ meat @ xtx_inv)
    se = np.sqrt(np.diag(cov))

    out: dict[str, dict[str, float]] = {}
    for i, name in enumerate(col_names):
        z = float(beta[i] / se[i])
        out[name] = {
            "coef": float(beta[i]),
            "se_hc1": float(se[i]),
            "t_stat": z,
            "p_value_two_sided": normal_two_sided_p(z),
            "ci95_low": float(beta[i] - Z_975 * se[i]),
            "ci95_high": float(beta[i] + Z_975 * se[i]),
        }
    return out


def bootstrap_lift_ci(
    t_vals: np.ndarray,
    c_vals: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> dict[str, float]:
    """Deterministic user-level percentile bootstrap for % lift."""
    rng = np.random.default_rng(seed)
    n_t, n_c = len(t_vals), len(c_vals)
    lifts = np.empty(n_boot, dtype=np.float64)
    diffs = np.empty(n_boot, dtype=np.float64)
    chunk = 200
    idx = 0
    while idx < n_boot:
        b = min(chunk, n_boot - idx)
        mt = t_vals[rng.integers(0, n_t, size=(b, n_t))].mean(axis=1)
        mc = c_vals[rng.integers(0, n_c, size=(b, n_c))].mean(axis=1)
        diffs[idx : idx + b] = mt - mc
        lifts[idx : idx + b] = 100.0 * (mt / mc - 1.0)
        idx += b
    return {
        "n_boot": int(n_boot),
        "seed": int(seed),
        "diff_ci95_low": float(np.percentile(diffs, 2.5)),
        "diff_ci95_high": float(np.percentile(diffs, 97.5)),
        "pct_lift_ci95_low": float(np.percentile(lifts, 2.5)),
        "pct_lift_ci95_high": float(np.percentile(lifts, 97.5)),
    }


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


def run_experiment_analysis() -> dict[str, Any]:
    raw_exp_path = RAW_DIR / "experiment_assignment.csv"
    raw_orders_path = RAW_DIR / "orders.csv"
    hashes_before = {raw_exp_path.name: sha256_file(raw_exp_path), raw_orders_path.name: sha256_file(raw_orders_path)}

    delivered = pd.read_parquet(CLEAN_DIR / "delivered_orders.parquet")
    cancelled = pd.read_parquet(CLEAN_DIR / "cancelled_orders.parquet")
    cust_exp = pd.read_parquet(CLEAN_DIR / "customers_experiment.parquet")
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
    audit_p2 = json.loads((CLEAN_DIR / "cleaning_audit.json").read_text(encoding="utf-8"))

    # Verify full 42,000 assigned customers retained
    assert cust_exp["customer_id"].is_unique
    assert len(cust_exp) == audit_p2["raw_counts"]["experiment_assignment_rows"] == 42000
    assert set(cust_exp["experiment_group"].unique()) == {"free_delivery", "control"}
    assert str(delivered["order_created_at_ist"].dt.tz) == IST_TZ

    # Post-launch delivered night & day orders
    post_d = delivered.loc[delivered["order_created_at_ist"] >= LAUNCH_TS_IST].copy()
    post_d = post_d.merge(
        rider_costs.rename(columns={"hour": "order_hour_ist"}),
        on="order_hour_ist",
        how="left",
        validate="many_to_one",
    )
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg = float(cost_sheet["packaging_cost_per_order"])
    post_d["net_revenue_inr"] = gm_rate * (post_d["gmv"] - post_d["discount"]) + post_d["delivery_fee"]
    post_d["variable_cm_inr"] = post_d["net_revenue_inr"] - post_d["rider_cost_per_order"] - pkg

    post_night = post_d.loc[post_d["is_night"]].copy()
    post_day = post_d.loc[~post_d["is_night"]].copy()
    pre_d = delivered.loc[delivered["order_created_at_ist"] < LAUNCH_TS_IST].copy()
    pre_c = cancelled.loc[cancelled["order_created_at_ist"] < LAUNCH_TS_IST].copy()

    # Build user-level panel (1 row per assigned customer = 42,000 rows!)
    user_night = post_night.groupby("customer_id", as_index=False).agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_discount=("discount", "sum"),
        night_delivery_fee=("delivery_fee", "sum"),
        night_net_rev=("net_revenue_inr", "sum"),
        night_var_cm=("variable_cm_inr", "sum"),
    )
    user_day = post_day.groupby("customer_id", as_index=False).agg(
        day_orders=("order_id", "count"),
        day_gmv=("gmv", "sum"),
    )
    user_pre = pre_d.groupby("customer_id", as_index=False).agg(
        pre_orders=("order_id", "count"),
        pre_gmv=("gmv", "sum"),
    )
    user_pre_c = pre_c.groupby("customer_id", as_index=False).agg(pre_cancels=("order_id", "count"))

    panel = (
        cust_exp[["customer_id", "city", "signup_date", "experiment_group", "assigned_at"]]
        .merge(user_night, on="customer_id", how="left", validate="1:1")
        .merge(user_day, on="customer_id", how="left", validate="1:1")
        .merge(user_pre, on="customer_id", how="left", validate="1:1")
        .merge(user_pre_c, on="customer_id", how="left", validate="1:1")
    )
    fill_zero_cols = [
        "night_orders", "night_gmv", "night_discount", "night_delivery_fee",
        "night_net_rev", "night_var_cm", "day_orders", "day_gmv",
        "pre_orders", "pre_gmv", "pre_cancels",
    ]
    panel[fill_zero_cols] = panel[fill_zero_cols].fillna(0.0)
    panel["night_orders"] = panel["night_orders"].astype("int64")
    panel["day_orders"] = panel["day_orders"].astype("int64")
    panel["pre_orders"] = panel["pre_orders"].astype("int64")
    panel["pre_active"] = (panel["pre_orders"] > 0).astype("int64")
    panel["any_night_order"] = (panel["night_orders"] > 0).astype("int64")
    panel["signup_tenure_days"] = (pd.Timestamp("2026-09-28") - pd.to_datetime(panel["signup_date"])).dt.days.astype("float64")
    panel["treated"] = (panel["experiment_group"] == "free_delivery").astype("int64")

    t_df = panel.loc[panel["treated"] == 1]
    c_df = panel.loc[panel["treated"] == 0]

    # -----------------------------------------------------------------------
    # Primary Q12: Unadjusted Intention-to-Treat (ITT)
    # -----------------------------------------------------------------------
    itt_stats = welch_diff_stats(
        t_df["night_orders"].to_numpy(dtype=np.float64),
        c_df["night_orders"].to_numpy(dtype=np.float64),
    )
    boot_stats = bootstrap_lift_ci(
        t_df["night_orders"].to_numpy(dtype=np.float64),
        c_df["night_orders"].to_numpy(dtype=np.float64),
        n_boot=2000,
        seed=42,
    )

    total_night_t = int(t_df["night_orders"].sum())
    total_night_c = int(c_df["night_orders"].sum())
    zero_night_t = int((t_df["night_orders"] == 0).sum())
    zero_night_c = int((c_df["night_orders"] == 0).sum())

    # Secondary decomposition: Extensive margin (conversion to >=1 night order) vs Intensive (orders among buyers)
    conv_t = float(t_df["any_night_order"].mean())
    conv_c = float(c_df["any_night_order"].mean())
    conv_stats = welch_diff_stats(
        t_df["any_night_order"].to_numpy(dtype=np.float64),
        c_df["any_night_order"].to_numpy(dtype=np.float64),
    )
    int_t = t_df.loc[t_df["night_orders"] > 0, "night_orders"].to_numpy(dtype=np.float64)
    int_c = c_df.loc[c_df["night_orders"] > 0, "night_orders"].to_numpy(dtype=np.float64)
    int_stats = welch_diff_stats(int_t, int_c)

    # -----------------------------------------------------------------------
    # SRM & Baseline Balance Checks
    # -----------------------------------------------------------------------
    n_t, n_c = len(t_df), len(c_df)
    exp_half = len(panel) / 2.0
    srm_chi2 = ((n_t - exp_half) ** 2 + (n_c - exp_half) ** 2) / exp_half
    srm_p = normal_two_sided_p(math.sqrt(srm_chi2))

    city_ct = pd.crosstab(panel["experiment_group"], panel["city"])
    obs = city_ct.values.astype(float)
    exp_mat = (obs.sum(axis=1, keepdims=True) @ obs.sum(axis=0, keepdims=True)) / obs.sum()
    city_chi2 = float(((obs - exp_mat) ** 2 / exp_mat).sum())
    city_p = chi2_df3_sf(city_chi2)

    pre_act_stats = welch_diff_stats(
        t_df["pre_active"].to_numpy(dtype=np.float64),
        c_df["pre_active"].to_numpy(dtype=np.float64),
    )
    pre_ord_stats = welch_diff_stats(
        t_df["pre_orders"].to_numpy(dtype=np.float64),
        c_df["pre_orders"].to_numpy(dtype=np.float64),
    )
    pre_gmv_stats = welch_diff_stats(
        t_df["pre_gmv"].to_numpy(dtype=np.float64),
        c_df["pre_gmv"].to_numpy(dtype=np.float64),
    )
    tenure_stats = welch_diff_stats(
        t_df["signup_tenure_days"].to_numpy(dtype=np.float64),
        c_df["signup_tenure_days"].to_numpy(dtype=np.float64),
    )

    # -----------------------------------------------------------------------
    # Pre-treatment Covariate-Adjusted Sensitivity (OLS with White HC1 SEs)
    # -----------------------------------------------------------------------
    y = panel["night_orders"].to_numpy(dtype=np.float64)
    tr = panel["treated"].to_numpy(dtype=np.float64)
    pa_c = panel["pre_active"].to_numpy(dtype=np.float64) - float(panel["pre_active"].mean())
    tn_c = panel["signup_tenure_days"].to_numpy(dtype=np.float64) - float(panel["signup_tenure_days"].mean())
    po_c = panel["pre_orders"].to_numpy(dtype=np.float64) - float(panel["pre_orders"].mean())

    # Model 1 (specified pre-treatment covariates: pre_active + signup_tenure)
    X_adj1 = np.column_stack([np.ones(len(panel)), tr, pa_c, tn_c])
    ols_adj1 = ols_hc1(y, X_adj1, ["intercept", "treated", "pre_active_centered", "signup_tenure_centered"])
    adj1_lift_pct = 100.0 * (ols_adj1["treated"]["coef"] / ols_adj1["intercept"]["coef"])

    # Model 2 (expanded pre-treatment: pre_active + signup_tenure + pre_orders)
    X_adj2 = np.column_stack([np.ones(len(panel)), tr, pa_c, tn_c, po_c])
    ols_adj2 = ols_hc1(
        y,
        X_adj2,
        ["intercept", "treated", "pre_active_centered", "signup_tenure_centered", "pre_orders_centered"],
    )
    adj2_lift_pct = 100.0 * (ols_adj2["treated"]["coef"] / ols_adj2["intercept"]["coef"])

    # -----------------------------------------------------------------------
    # Novelty-Effect Analysis (Weeks 9-16)
    # -----------------------------------------------------------------------
    post_night["dt"] = pd.to_datetime(post_night["order_date_ist"])
    post_night["week_num"] = ((post_night["dt"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    post_night_grp = post_night.merge(
        panel[["customer_id", "treated"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )

    weekly_novelty: list[dict[str, Any]] = []
    for wk in range(9, 17):
        sub_wk = post_night_grp.loc[post_night_grp["week_num"] == wk]
        wk_counts = sub_wk.groupby("customer_id").size().rename("wk_orders")
        wk_panel = panel[["customer_id", "treated"]].merge(wk_counts, on="customer_id", how="left").fillna({"wk_orders": 0})
        t_wk = wk_panel.loc[wk_panel["treated"] == 1, "wk_orders"].to_numpy(dtype=np.float64)
        c_wk = wk_panel.loc[wk_panel["treated"] == 0, "wk_orders"].to_numpy(dtype=np.float64)
        ws = welch_diff_stats(t_wk, c_wk)
        weekly_novelty.append(
            {
                "week_num": int(wk),
                "orders_treatment": int(t_wk.sum()),
                "orders_control": int(c_wk.sum()),
                "orders_per_user_treatment": ws["mean_treatment"],
                "orders_per_user_control": ws["mean_control"],
                "abs_diff": ws["abs_diff"],
                "pct_lift": ws["pct_lift"],
                "pct_lift_delta_ci95_low": ws["pct_lift_delta_ci95_low"],
                "pct_lift_delta_ci95_high": ws["pct_lift_delta_ci95_high"],
                "p_value_two_sided": ws["p_value_two_sided"],
            }
        )

    # Compare Early (Weeks 9-12) vs Late (Weeks 13-16)
    early_lift_stats = welch_diff_stats(
        panel.loc[panel["treated"] == 1, ["customer_id"]].merge(
            post_night_grp.loc[post_night_grp["week_num"].isin([9, 10, 11, 12])].groupby("customer_id").size().rename("o"),
            on="customer_id", how="left"
        )["o"].fillna(0).to_numpy(dtype=np.float64),
        panel.loc[panel["treated"] == 0, ["customer_id"]].merge(
            post_night_grp.loc[post_night_grp["week_num"].isin([9, 10, 11, 12])].groupby("customer_id").size().rename("o"),
            on="customer_id", how="left"
        )["o"].fillna(0).to_numpy(dtype=np.float64),
    )
    late_lift_stats = welch_diff_stats(
        panel.loc[panel["treated"] == 1, ["customer_id"]].merge(
            post_night_grp.loc[post_night_grp["week_num"].isin([13, 14, 15, 16])].groupby("customer_id").size().rename("o"),
            on="customer_id", how="left"
        )["o"].fillna(0).to_numpy(dtype=np.float64),
        panel.loc[panel["treated"] == 0, ["customer_id"]].merge(
            post_night_grp.loc[post_night_grp["week_num"].isin([13, 14, 15, 16])].groupby("customer_id").size().rename("o"),
            on="customer_id", how="left"
        )["o"].fillna(0).to_numpy(dtype=np.float64),
    )

    # -----------------------------------------------------------------------
    # City-level Lift & Daytime Spillover / Cannibalization & Unit-Econ Tie-In
    # -----------------------------------------------------------------------
    city_lift: list[dict[str, Any]] = []
    for city, sub in panel.groupby("city"):
        cs = welch_diff_stats(
            sub.loc[sub["treated"] == 1, "night_orders"].to_numpy(dtype=np.float64),
            sub.loc[sub["treated"] == 0, "night_orders"].to_numpy(dtype=np.float64),
        )
        city_lift.append({"city": str(city), **cs})

    day_spillover = welch_diff_stats(
        t_df["day_orders"].to_numpy(dtype=np.float64),
        c_df["day_orders"].to_numpy(dtype=np.float64),
    )
    night_gmv_per_user = welch_diff_stats(
        t_df["night_gmv"].to_numpy(dtype=np.float64),
        c_df["night_gmv"].to_numpy(dtype=np.float64),
    )
    night_var_cm_per_user = welch_diff_stats(
        t_df["night_var_cm"].to_numpy(dtype=np.float64),
        c_df["night_var_cm"].to_numpy(dtype=np.float64),
    )

    # Verify treatment fee compliance
    post_night_fee = (
        post_night.merge(cust_exp[["customer_id", "experiment_group"]], on="customer_id")
        .groupby(["experiment_group", "delivery_fee"])
        .size()
        .to_dict()
    )
    fee_compliance = {f"{k[0]}_fee_{float(k[1])}": int(v) for k, v in post_night_fee.items()}

    hashes_after = {raw_exp_path.name: sha256_file(raw_exp_path), raw_orders_path.name: sha256_file(raw_orders_path)}

    results: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "timezone": IST_TZ,
        "launch_timestamp_ist": str(LAUNCH_TS_IST),
        "method": "Intention-to-Treat (ITT) on all 42,000 assigned customers (randomization unit = customer_id)",
        "lift_formula": "100 * (treatment_orders_per_user / control_orders_per_user - 1)",
        "Q12_primary_itt": {
            "assigned_users_total": int(len(panel)),
            "assigned_users_free_delivery": int(n_t),
            "assigned_users_control": int(n_c),
            "zero_night_order_users_free_delivery": zero_night_t,
            "zero_night_order_users_control": zero_night_c,
            "total_post_launch_night_orders_free_delivery": total_night_t,
            "total_post_launch_night_orders_control": total_night_c,
            "total_post_launch_night_orders_all": total_night_t + total_night_c,
            "night_orders_per_user_free_delivery": itt_stats["mean_treatment"],
            "night_orders_per_user_control": itt_stats["mean_control"],
            "absolute_diff_orders_per_user": itt_stats["abs_diff"],
            "se_diff": itt_stats["se_diff"],
            "welch_df": itt_stats["welch_df"],
            "t_stat": itt_stats["t_stat"],
            "p_value_two_sided": itt_stats["p_value_two_sided"],
            "diff_ci95_low": itt_stats["diff_ci95_low"],
            "diff_ci95_high": itt_stats["diff_ci95_high"],
            "pct_lift": itt_stats["pct_lift"],
            "pct_lift_delta_ci95_low": itt_stats["pct_lift_delta_ci95_low"],
            "pct_lift_delta_ci95_high": itt_stats["pct_lift_delta_ci95_high"],
            "bootstrap_ci95": boot_stats,
        },
        "margin_decomposition": {
            "extensive_margin_any_night_order": conv_stats,
            "intensive_margin_orders_among_buyers": int_stats,
            "night_buyer_rate_free_delivery": conv_t,
            "night_buyer_rate_control": conv_c,
        },
        "randomization_checks": {
            "srm_chi2": float(srm_chi2),
            "srm_p_value": srm_p,
            "city_chi2_stat": city_chi2,
            "city_chi2_df": 3,
            "city_chi2_p_value": city_p,
            "pre_launch_active_pct": pre_act_stats,
            "pre_launch_orders_per_user": pre_ord_stats,
            "pre_launch_gmv_per_user": pre_gmv_stats,
            "signup_tenure_days": tenure_stats,
            "fee_compliance_post_launch_night": fee_compliance,
        },
        "covariate_adjusted_sensitivity": {
            "model_pre_active_and_tenure": {
                "ols_hc1": ols_adj1,
                "implied_pct_lift_vs_control_mean": adj1_lift_pct,
            },
            "model_pre_active_tenure_and_pre_orders": {
                "ols_hc1": ols_adj2,
                "implied_pct_lift_vs_control_mean": adj2_lift_pct,
            },
        },
        "novelty_effect": {
            "weekly_w9_to_w16": weekly_novelty,
            "early_w9_to_w12": early_lift_stats,
            "late_w13_to_w16": late_lift_stats,
        },
        "city_level_lift": city_lift,
        "daytime_spillover_check": day_spillover,
        "economic_impact_per_assigned_user": {
            "note": "Variable CM excludes fixed night store cost; positive order lift alone does NOT prove profitability improvement.",
            "night_gmv_per_user": night_gmv_per_user,
            "night_variable_cm_per_user": night_var_cm_per_user,
        },
    }

    bad_vals = check_no_nan_or_inf(results)

    validations = {
        "raw_files_unchanged_sha256": hashes_before == hashes_after,
        "all_42000_assigned_users_preserved": len(panel) == 42000 and panel["customer_id"].is_unique,
        "zero_order_users_included": zero_night_t > 0 and zero_night_c > 0 and (zero_night_t + zero_night_c == int((panel["night_orders"] == 0).sum())),
        "treatment_plus_control_reconcile_users": n_t + n_c == 42000,
        "treatment_plus_control_reconcile_night_orders": total_night_t + total_night_c == len(post_night),
        "ist_boundaries_exact": bool(
            (post_night["order_created_at_ist"] >= LAUNCH_TS_IST).all()
            and sorted(post_night["order_hour_ist"].unique().tolist()) == [0, 1, 2, 3]
        ),
        "no_duplicate_night_order_ids": bool(post_night["order_id"].is_unique),
        "exact_lift_formula_verified": math.isclose(
            itt_stats["pct_lift"],
            100.0 * ((total_night_t / n_t) / (total_night_c / n_c) - 1.0),
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "weekly_novelty_sums_to_total_night_orders": (
            sum(w["orders_treatment"] for w in weekly_novelty) == total_night_t
            and sum(w["orders_control"] for w in weekly_novelty) == total_night_c
        ),
        "city_lift_sums_to_total_night_orders": (
            sum(int(round(c["n_treatment"] * c["mean_treatment"])) for c in city_lift) == total_night_t
            and sum(int(round(c["n_control"] * c["mean_control"])) for c in city_lift) == total_night_c
        ),
        "fee_compliance_100pct_clean": (
            fee_compliance.get("free_delivery_fee_0.0", 0) == total_night_t
            and fee_compliance.get("control_fee_25.0", 0) == total_night_c
        ),
        "no_nan_or_inf_values": len(bad_vals) == 0,
    }

    failed = [k for k, v in validations.items() if not v]
    if failed:
        raise AssertionError(f"Experiment validations failed: {failed} | bad={bad_vals}")

    results["validations"] = validations
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    out = run_experiment_analysis()
    q12 = out["Q12_primary_itt"]
    print(f"Saved experiment results to {OUT_PATH.relative_to(REPO_ROOT)}")
    print("Validations passed:", sum(out["validations"].values()), "/", len(out["validations"]))
    print(
        f"Q12 ITT: free_delivery={q12['night_orders_per_user_free_delivery']:.6f}, "
        f"control={q12['night_orders_per_user_control']:.6f}, "
        f"lift={q12['pct_lift']:.2f}% "
        f"(Delta 95% CI: [{q12['pct_lift_delta_ci95_low']:.2f}%, {q12['pct_lift_delta_ci95_high']:.2f}%])"
    )
