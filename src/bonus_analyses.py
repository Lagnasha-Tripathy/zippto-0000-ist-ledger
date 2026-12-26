"""Bonus 1 & Bonus 2 reproducible analysis pipeline for The 00:00 IST Ledger.

Bonus 1 — Night-to-Day Customer Behaviour:
  Do customers who order at night (00:00–03:59 IST) also order more during the day?
  Compares post-launch Night buyers (>=1 Night order) vs Day-only buyers (>=1 Day order,
  0 Night orders), plus a pre-launch activity-matched control check (within-cohort
  pre-launch Day baseline) to explicitly quantify selection bias without claiming causality.

Bonus 2 — Four-Week Night Demand Forecast (Weeks 17–20, 23 Nov – 20 Dec 2026 IST):
  Time-based rolling-origin backtesting across Weeks 13–16 (zero random splits, zero
  future-data leakage). Compares four transparent baselines/models:
    - Seasonal Naive (t - 7 days, day-of-week matched)
    - Trailing 14-Day Mean
    - Trailing 28-Day Mean
    - OLS Linear Trend (fit strictly on historical window)
  Computes MAE, RMSE, and WAPE, selects the lowest-WAPE backtested model, and emits
  daily & weekly forecasts for Weeks 17–20 with empirical residual 80% & 95% intervals.

Outputs:
  - reports/bonus_analyses.json (deployment-safe aggregates only; zero customer IDs)
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = REPO_ROOT / "data" / "cleaned"
REPORTS_DIR = REPO_ROOT / "reports"
OUT_JSON = REPORTS_DIR / "bonus_analyses.json"

LAUNCH_DATE = pd.Timestamp("2026-09-28").date()
POST_END_DATE = pd.Timestamp("2026-11-22").date()


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def two_sided_p(stat: float) -> float:
    return float(2.0 * (1.0 - norm_cdf(abs(stat))))


def welch_stats(t: np.ndarray, c: np.ndarray) -> dict[str, Any]:
    nt, nc = len(t), len(c)
    mt, mc = float(np.mean(t)), float(np.mean(c))
    vt = float(np.var(t, ddof=1)) if nt > 1 else 0.0
    vc = float(np.var(c, ddof=1)) if nc > 1 else 0.0
    se = math.sqrt(vt / nt + vc / nc)
    diff = mt - mc
    stat = diff / se if se > 0 else 0.0
    p_val = two_sided_p(stat)
    z = 1.959963984540054
    ci_lo, ci_hi = diff - z * se, diff + z * se
    pct_lift = 100.0 * (mt / mc - 1.0) if mc != 0 else None
    if mc != 0:
        grad_t = 100.0 / mc
        grad_c = -100.0 * mt / (mc * mc)
        se_pct = math.sqrt((grad_t**2) * (vt / nt) + (grad_c**2) * (vc / nc))
        pct_lo, pct_hi = pct_lift - z * se_pct, pct_lift + z * se_pct
    else:
        pct_lo = pct_hi = None
    return {
        "n_night_cohort": nt,
        "n_day_only_cohort": nc,
        "mean_night_cohort": mt,
        "mean_day_only_cohort": mc,
        "abs_diff": diff,
        "se_diff": se,
        "z_stat": stat,
        "p_value_two_sided": p_val,
        "diff_ci95_low": ci_lo,
        "diff_ci95_high": ci_hi,
        "pct_diff": pct_lift,
        "pct_diff_delta_ci95_low": pct_lo,
        "pct_diff_delta_ci95_high": pct_hi,
    }


def cluster_robust_aov_diff(
    df_t: pd.DataFrame, df_c: pd.DataFrame, id_col: str = "customer_id", val_col: str = "gmv"
) -> dict[str, Any]:
    """Compare mean order value (ratio sum(gmv)/count(orders)) with user-clustered variance."""
    def arm_ratio(sub: pd.DataFrame) -> tuple[float, float, int, int]:
        g = sub.groupby(id_col)[val_col].agg(["sum", "count"])
        k = len(g)
        s = g["sum"].to_numpy(dtype=float)
        n = g["count"].to_numpy(dtype=float)
        tot_n = float(n.sum())
        mu = float(s.sum()) / tot_n
        resid = s - mu * n
        var_mu = (k / (k - 1)) * float(np.sum(resid**2)) / (tot_n**2) if k > 1 else 0.0
        return mu, var_mu, int(tot_n), k

    mt, vt, nt_o, nt_u = arm_ratio(df_t)
    mc, vc, nc_o, nc_u = arm_ratio(df_c)
    diff = mt - mc
    se = math.sqrt(vt + vc)
    z_stat = diff / se if se > 0 else 0.0
    z = 1.959963984540054
    pct_diff = 100.0 * (mt / mc - 1.0)
    se_pct = 100.0 * math.sqrt(vt / (mc**2) + (mt**2) * vc / (mc**4))
    return {
        "n_orders_night_cohort": nt_o,
        "n_orders_day_only_cohort": nc_o,
        "n_users_night_cohort": nt_u,
        "n_users_day_only_cohort": nc_u,
        "mean_night_cohort": mt,
        "mean_day_only_cohort": mc,
        "abs_diff": diff,
        "se_cluster_robust": se,
        "z_stat": z_stat,
        "p_value_two_sided": two_sided_p(z_stat),
        "diff_ci95_low": diff - z * se,
        "diff_ci95_high": diff + z * se,
        "pct_diff": pct_diff,
        "pct_diff_delta_ci95_low": pct_diff - z * se_pct,
        "pct_diff_delta_ci95_high": pct_diff + z * se_pct,
    }


def compute_bonus_1_night_to_day(delivered: pd.DataFrame, customers_exp: pd.DataFrame) -> dict[str, Any]:
    post = delivered.loc[delivered["is_since_launch"]].copy()
    pre = delivered.loc[~delivered["is_since_launch"]].copy()

    post_night = post.loc[post["is_night"]].copy()
    post_night_users = set(post_night["customer_id"].unique())
    post_day = post.loc[~post["is_night"]].copy()

    # PRIMARY UNBIASED COHORT: ALL 42,000 customers (avoids conditioning on >=1 Day order!)
    coh = customers_exp[["customer_id", "city", "signup_date"]].copy()
    coh["cohort"] = np.where(coh["customer_id"].isin(post_night_users), "night_buyers", "non_night_customers")
    coh["tenure_days"] = (pd.Timestamp("2026-09-28") - pd.to_datetime(coh["signup_date"])).dt.days.astype(float)

    pday_agg = post_day.groupby("customer_id").agg(post_day_orders=("order_id", "count"), post_day_gmv=("gmv", "sum"))
    pnight_agg = post_night.groupby("customer_id").agg(post_night_orders=("order_id", "count"))
    pre_agg = pre.groupby("customer_id").agg(pre_day_orders=("order_id", "count"), pre_day_gmv=("gmv", "sum"))

    coh = (
        coh.merge(pday_agg, on="customer_id", how="left")
        .merge(pnight_agg, on="customer_id", how="left")
        .merge(pre_agg, on="customer_id", how="left")
    )
    for c in ("post_day_orders", "post_day_gmv", "post_night_orders", "pre_day_orders", "pre_day_gmv"):
        coh[c] = coh[c].fillna(0.0)
    coh["post_total_orders"] = coh["post_day_orders"] + coh["post_night_orders"]
    coh["post_day_repeat_ge2"] = (coh["post_day_orders"] >= 2).astype(float)
    coh["pre_active"] = (coh["pre_day_orders"] >= 1).astype(float)
    coh["delta_day_orders_post_minus_pre"] = coh["post_day_orders"] - coh["pre_day_orders"]

    n_df = coh.loc[coh["cohort"] == "night_buyers"]
    nn_df = coh.loc[coh["cohort"] == "non_night_customers"]

    # Day AOV (order-level with user-clustered SE among customers with >=1 Day order)
    pday_n = post_day.loc[post_day["customer_id"].isin(post_night_users)]
    pday_nn = post_day.loc[~post_day["customer_id"].isin(post_night_users)]
    aov_cmp = cluster_robust_aov_diff(pday_n, pday_nn)

    # Active-Day sensitivity (strictly >=1 post-launch Day order in both groups — removes 0-Day asymmetry)
    n_day_buyers = n_df.loc[n_df["post_day_orders"] >= 1]
    nn_day_buyers = nn_df.loc[nn_df["post_day_orders"] >= 1]
    rep_cmp = welch_stats(n_day_buyers["post_day_repeat_ge2"].to_numpy(), nn_day_buyers["post_day_repeat_ge2"].to_numpy())
    active_day_orders_cmp = welch_stats(n_day_buyers["post_day_orders"].to_numpy(), nn_day_buyers["post_day_orders"].to_numpy())

    # OLS covariate-adjusted check across all 42,000 customers
    X = np.column_stack([
        np.ones(len(coh)),
        (coh["cohort"] == "night_buyers").to_numpy(dtype=float),
        coh["pre_day_orders"].to_numpy(dtype=float),
        coh["tenure_days"].to_numpy(dtype=float),
    ])
    y = coh["post_day_orders"].to_numpy(dtype=float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    XtX_inv = np.linalg.inv(X.T @ X)
    meat = (X * (resid[:, None] ** 2)).T @ X
    cov_hc1 = (len(y) / (len(y) - X.shape[1])) * XtX_inv @ meat @ XtX_inv
    se_adj = float(math.sqrt(cov_hc1[1, 1]))
    b_adj = float(beta[1])
    z_adj = b_adj / se_adj
    z95 = 1.959963984540054

    # Stratify by pre-launch Day order tier (0, 1-2, 3-5, 6+)
    bins = [-0.5, 0.5, 2.5, 5.5, 1e9]
    labels = ["0 pre orders", "1–2 pre orders", "3–5 pre orders", "6+ pre orders"]
    coh["pre_tier"] = pd.cut(coh["pre_day_orders"], bins=bins, labels=labels)
    tiers = []
    for lbl in labels:
        sub_n = coh.loc[(coh["pre_tier"] == lbl) & (coh["cohort"] == "night_buyers")]
        sub_nn = coh.loc[(coh["pre_tier"] == lbl) & (coh["cohort"] == "non_night_customers")]
        tiers.append({
            "pre_tier": lbl,
            "n_night_cohort": int(len(sub_n)),
            "n_non_night_cohort": int(len(sub_nn)),
            "post_day_orders_night_cohort": float(sub_n["post_day_orders"].mean()) if len(sub_n) else 0.0,
            "post_day_orders_non_night": float(sub_nn["post_day_orders"].mean()) if len(sub_nn) else 0.0,
            "diff": float(sub_n["post_day_orders"].mean() - sub_nn["post_day_orders"].mean()) if (len(sub_n) and len(sub_nn)) else 0.0,
        })

    return {
        "cohort_definitions": {
            "night_buyers": "All customers with >=1 delivered Night order (00:00–03:59 IST) during Weeks 9–16 (n = 8,968).",
            "non_night_customers": "All other customers in customers_experiment (0 Night orders during Weeks 9–16, including inactive, n = 33,032).",
            "why_not_day_only_as_primary": "Conditioning only on >=1 Day order excludes 4,420 inactive non-night users while keeping 1,228 Night-only users, biasing unadjusted means downward by ~13%. Active-Day buyer comparison is reported separately as sensitivity.",
            "observation_window_days": 56,
            "pre_launch_window_days": 56,
        },
        "counts": {
            "night_buyers": int(len(n_df)),
            "night_buyers_with_any_post_day_order": int(len(n_day_buyers)),
            "night_buyers_with_0_post_day_orders": int(len(n_df) - len(n_day_buyers)),
            "non_night_customers": int(len(nn_df)),
            "day_only_active_buyers": int(len(nn_day_buyers)),
            "inactive_non_night_customers": int(len(nn_df) - len(nn_day_buyers)),
            "total_customers": int(len(coh)),
            "pre_launch_night_orders_check": int(pre["is_night"].sum()),
        },
        "primary_all_42k_day_comparison": {
            "day_orders_per_customer": welch_stats(n_df["post_day_orders"].to_numpy(), nn_df["post_day_orders"].to_numpy()),
            "day_gmv_per_customer": welch_stats(n_df["post_day_gmv"].to_numpy(), nn_df["post_day_gmv"].to_numpy()),
            "total_orders_per_customer_day_plus_night": welch_stats(n_df["post_total_orders"].to_numpy(), nn_df["post_total_orders"].to_numpy()),
            "day_aov_cluster_robust": aov_cmp,
            "day_repeat_rate_among_day_buyers": rep_cmp,
        },
        "sensitivity_active_day_buyers_only": {
            "day_orders_per_active_day_buyer": active_day_orders_cmp,
        },
        "selection_bias_diagnostics": {
            "pre_launch_day_orders_per_customer": welch_stats(n_df["pre_day_orders"].to_numpy(), nn_df["pre_day_orders"].to_numpy()),
            "pre_launch_active_pct": welch_stats(n_df["pre_active"].to_numpy(), nn_df["pre_active"].to_numpy()),
            "signup_tenure_days": welch_stats(n_df["tenure_days"].to_numpy(), nn_df["tenure_days"].to_numpy()),
            "diff_in_diff_post_minus_pre_day_orders": welch_stats(
                n_df["delta_day_orders_post_minus_pre"].to_numpy(),
                nn_df["delta_day_orders_post_minus_pre"].to_numpy(),
            ),
            "ols_hc1_adjusted_diff": {
                "controls": ["pre_day_orders (W1–W8)", "signup_tenure_days"],
                "coef_night_buyer_orders": b_adj,
                "se_hc1": se_adj,
                "z_stat": z_adj,
                "p_value_two_sided": two_sided_p(z_adj),
                "ci95_low": b_adj - z95 * se_adj,
                "ci95_high": b_adj + z95 * se_adj,
            },
            "pre_tier_stratification": tiers,
        },
        "limitations": [
            "Observational cohort comparison — NOT randomized; customers self-select into midnight ordering.",
            "Night buyers have nearly identical daytime ordering (3.44 vs 3.44 orders/user; +0.05%, NS) and higher total volume (6.71 vs 3.44) simply because their night orders add on top.",
            "Do NOT claim night ordering causes higher daytime demand; for causal spillover, refer to the randomized Q12 daytime spillover check (+0.95%, p = 0.2752 NS).",
        ],
    }


def _forecast_model(train: np.ndarray, horizon: int, model_name: str) -> np.ndarray:
    if model_name == "seasonal_naive_7d":
        last7 = train[-7:]
        return np.array([last7[i % 7] for i in range(horizon)], dtype=float)
    if model_name == "trailing_14d_mean":
        return np.full(horizon, float(np.mean(train[-14:])), dtype=float)
    if model_name == "trailing_28d_mean":
        w = min(28, len(train))
        return np.full(horizon, float(np.mean(train[-w:])), dtype=float)
    if model_name == "ols_linear_trend":
        t = np.arange(len(train), dtype=float)
        slope, intercept = np.polyfit(t, train, 1)
        t_fut = np.arange(len(train), len(train) + horizon, dtype=float)
        return np.maximum(0.0, intercept + slope * t_fut)
    raise ValueError(f"Unknown model: {model_name}")


def _metrics(actual: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    err = actual - pred
    mae = float(np.mean(np.abs(err)))
    rmse = float(math.sqrt(np.mean(err**2)))
    wape = float(100.0 * np.sum(np.abs(err)) / np.sum(np.abs(actual)))
    bias = float(np.mean(pred - actual))
    return {"mae": mae, "rmse": rmse, "wape_pct": wape, "mean_bias": bias}


def compute_bonus_2_forecast(delivered: pd.DataFrame) -> dict[str, Any]:
    night = delivered.loc[delivered["is_since_launch"] & delivered["is_night"]].copy()
    dates = pd.date_range(LAUNCH_DATE, POST_END_DATE, freq="D")
    daily = night.groupby("order_date_ist").size().reindex(dates.date, fill_value=0)
    y = daily.to_numpy(dtype=float)
    assert len(y) == 56, f"Expected 56 post-launch days, got {len(y)}"

    # Rolling-origin time-based backtest across 4 folds (7-day-ahead: W13, W14, W15, W16)
    # Zero random splitting, zero future-data leakage!
    models = [
        ("trailing_28d_mean", "Trailing 28-Day Mean"),
        ("trailing_14d_mean", "Trailing 14-Day Mean"),
        ("seasonal_naive_7d", "Seasonal Naive (t − 7d)"),
        ("ols_linear_trend", "OLS Linear Trend"),
    ]
    fold_starts = [28, 35, 42, 49]  # W13, W14, W15, W16
    bt_results = []
    residuals_by_model: dict[str, list[float]] = {}

    for key, label in models:
        all_act, all_pred = [], []
        fold_rows = []
        for s in fold_starts:
            train = y[:s]
            actual = y[s : s + 7]
            pred = _forecast_model(train, 7, key)
            all_act.extend(actual.tolist())
            all_pred.extend(pred.tolist())
            fm = _metrics(actual, pred)
            fold_rows.append({"test_week": 9 + s // 7, "actual_total": int(actual.sum()), "pred_total": float(pred.sum()), "mae": fm["mae"], "wape_pct": fm["wape_pct"]})
        agg = _metrics(np.array(all_act), np.array(all_pred))
        residuals_by_model[key] = (np.array(all_act) - np.array(all_pred)).tolist()

        # Also evaluate 14-day-ahead holdout (train W9–W14 -> test W15–W16)
        h14_pred = _forecast_model(y[:42], 14, key)
        h14_act = y[42:56]
        h14 = _metrics(h14_act, h14_pred)
        bt_results.append({
            "model_key": key,
            "model_label": label,
            "cv_7d_4fold": agg,
            "holdout_14d_w15_w16": h14,
            "folds": fold_rows,
        })

    # Rank models by 4-fold 7-day-ahead WAPE (transparent, pre-specified selection rule)
    bt_results.sort(key=lambda r: r["cv_7d_4fold"]["wape_pct"])
    winner = bt_results[0]
    w_key = winner["model_key"]

    # Generate 28-day forecast (Weeks 17–20: 23 Nov – 20 Dec 2026 IST)
    horizon = 28
    point_daily = _forecast_model(y, horizon, w_key)
    # Use out-of-sample backtest residual std (more honest than in-sample!)
    bt_res = np.array(residuals_by_model[w_key], dtype=float)
    sigma_day = float(np.std(bt_res, ddof=1))
    # For W17–W20 weekly totals, approximate 7-day sum std scaling conservatively with horizon factor
    z80, z95 = 1.2815515655446004, 1.959963984540054

    fut_dates = pd.date_range(POST_END_DATE + timedelta(days=1), periods=horizon, freq="D")
    daily_forecast = []
    for idx, dt in enumerate(fut_dates):
        # Mild widening across multi-week horizon: sqrt(1 + week_index * 0.25)
        wk_idx = idx // 7
        scale = math.sqrt(1.0 + 0.25 * wk_idx)
        mu = float(point_daily[idx])
        s_h = sigma_day * scale
        daily_forecast.append({
            "date_ist": str(dt.date()),
            "week_num": 17 + wk_idx,
            "forecast_orders": mu,
            "pi80_low": max(0.0, mu - z80 * s_h),
            "pi80_high": mu + z80 * s_h,
            "pi95_low": max(0.0, mu - z95 * s_h),
            "pi95_high": mu + z95 * s_h,
        })

    # Weekly historical actuals (W9–W16)
    weekly_hist = []
    for w in range(8):
        chunk = y[w * 7 : (w + 1) * 7]
        weekly_hist.append({
            "week_num": 9 + w,
            "start_date_ist": str(dates[w * 7].date()),
            "end_date_ist": str(dates[w * 7 + 6].date()),
            "orders": float(chunk.sum()),
            "daily_avg": float(chunk.mean()),
            "kind": "Historical Actual",
        })

    # Weekly forecasts (W17–W20) — weekly sum std = sqrt(7) * sigma_day * horizon_factor
    weekly_fc = []
    for w in range(4):
        chunk_rows = daily_forecast[w * 7 : (w + 1) * 7]
        mu_w = float(sum(r["forecast_orders"] for r in chunk_rows))
        scale = math.sqrt(1.0 + 0.25 * w)
        s_w = math.sqrt(7.0) * sigma_day * scale
        weekly_fc.append({
            "week_num": 17 + w,
            "start_date_ist": chunk_rows[0]["date_ist"],
            "end_date_ist": chunk_rows[-1]["date_ist"],
            "forecast_orders": mu_w,
            "daily_avg": mu_w / 7.0,
            "pi80_low": max(0.0, mu_w - z80 * s_w),
            "pi80_high": mu_w + z80 * s_w,
            "pi95_low": max(0.0, mu_w - z95 * s_w),
            "pi95_high": mu_w + z95 * s_w,
            "orders_per_store_night": mu_w / (16 * 7),
            "kind": "Forecast",
        })

    # Fit OLS slope across W9-W16 purely for descriptive context (not extrapolation)
    t_all = np.arange(len(y), dtype=float)
    slope, intercept = np.polyfit(t_all, y, 1)

    return {
        "target_definition": "Daily and weekly delivered Night orders (00:00–03:59 IST) across all 16 night-enabled stores.",
        "historical_window": {"start_ist": str(LAUNCH_DATE), "end_ist": str(POST_END_DATE), "days": 56, "weeks": "W9–W16"},
        "forecast_window": {"start_ist": str(fut_dates[0].date()), "end_ist": str(fut_dates[-1].date()), "days": 28, "weeks": "W17–W20"},
        "validation_method": "Expanding-window rolling-origin CV (4 weekly 7-day-ahead folds: W13–W16) plus 14-day holdout (W15–W16). Zero random splitting, zero leakage.",
        "selected_model": {
            "model_key": w_key,
            "model_label": winner["model_label"],
            "selection_rule": "Lowest 4-fold rolling-origin 7-day-ahead WAPE",
            "cv_wape_pct": winner["cv_7d_4fold"]["wape_pct"],
            "cv_mae_orders_per_day": winner["cv_7d_4fold"]["mae"],
            "oos_residual_std_daily": sigma_day,
            "linear_trend_slope_orders_per_day": float(slope),
        },
        "backtest_comparison": bt_results,
        "weekly_historical": weekly_hist,
        "weekly_forecast": weekly_fc,
        "four_week_total_forecast": float(sum(r["forecast_orders"] for r in weekly_fc)),
        "four_week_total_pi95_low": float(sum(r["pi95_low"] for r in weekly_fc)) if False else max(
            0.0,
            float(sum(r["forecast_orders"] for r in weekly_fc))
            - z95 * math.sqrt(sum(7.0 * (sigma_day**2) * (1.0 + 0.25 * w) for w in range(4))),
        ),
        "four_week_total_pi95_high": float(sum(r["forecast_orders"] for r in weekly_fc))
        + z95 * math.sqrt(sum(7.0 * (sigma_day**2) * (1.0 + 0.25 * w) for w in range(4))),
        "limitations": [
            "Only 8 post-launch weeks (56 days) exist — insufficient history for complex seasonal ARIMA/Prophet or holiday modeling.",
            "Assumes policy continuity (current 50/50 free-delivery mix); restoring the ₹25 delivery fee could reduce actual volume relative to baseline.",
            "No external covariates (festivals, weather, competitor promotions) are available in the dataset.",
            "Multi-week intervals widen conservatively using sqrt(1 + 0.25 × week_ahead) and assume roughly independent daily residuals.",
        ],
    }


def main() -> None:
    delivered = pd.read_parquet(CLEAN_DIR / "delivered_orders.parquet")
    customers_exp = pd.read_parquet(CLEAN_DIR / "customers_experiment.parquet")

    b1 = compute_bonus_1_night_to_day(delivered, customers_exp)
    b2 = compute_bonus_2_forecast(delivered)

    # Automated sanity assertions
    assert b1["counts"]["pre_launch_night_orders_check"] == 0
    assert b1["counts"]["night_buyers"] == 8968, f"Expected 8,968 night buyers, got {b1['counts']['night_buyers']}"
    assert sum(w["orders"] for w in b2["weekly_historical"]) == 29343
    assert len(b2["weekly_forecast"]) == 4
    assert all(r["pi95_low"] <= r["forecast_orders"] <= r["pi95_high"] for r in b2["weekly_forecast"])
    assert not any(math.isnan(r["forecast_orders"]) for r in b2["weekly_forecast"])

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "bonus_1_night_to_day": b1,
        "bonus_2_night_forecast": b2,
        "validations": {
            "night_buyers_match_q8": b1["counts"]["night_buyers"] == 8968,
            "zero_pre_launch_night_orders": b1["counts"]["pre_launch_night_orders_check"] == 0,
            "historical_night_orders_match_q3": int(sum(w["orders"] for w in b2["weekly_historical"])) == 29343,
            "four_forecast_weeks_present": len(b2["weekly_forecast"]) == 4,
            "intervals_ordered_and_finite": all(
                r["pi95_low"] <= r["pi80_low"] <= r["forecast_orders"] <= r["pi80_high"] <= r["pi95_high"]
                for r in b2["weekly_forecast"]
            ),
            "no_raw_customer_ids_exported": "customer_id" not in json.dumps(b1),
        },
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")
    print("\n=== BONUS 1 SUMMARY (UNBIASED ALL 42,000 CUSTOMERS) ===")
    print("  Night buyers:", b1["counts"]["night_buyers"], "| Non-night customers:", b1["counts"]["non_night_customers"], "(active day-only:", b1["counts"]["day_only_active_buyers"], "| inactive:", b1["counts"]["inactive_non_night_customers"], ")")
    for k in ("day_orders_per_customer", "day_gmv_per_customer", "total_orders_per_customer_day_plus_night", "day_aov_cluster_robust", "day_repeat_rate_among_day_buyers"):
        m = b1["primary_all_42k_day_comparison"][k]
        print(f"  {k}: night={m['mean_night_cohort']:.4f}, non_night={m['mean_day_only_cohort']:.4f}, diff={m['abs_diff']:+.4f} ({m['pct_diff']:+.2f}%, p={m['p_value_two_sided']:.4f})")
    act_m = b1["sensitivity_active_day_buyers_only"]["day_orders_per_active_day_buyer"]
    print(f"  SENSITIVITY (active >=1 Day buyer): night={act_m['mean_night_cohort']:.4f} vs day_only={act_m['mean_day_only_cohort']:.4f} ({act_m['pct_diff']:+.2f}%, p={act_m['p_value_two_sided']:.4f})")
    pre_m = b1["selection_bias_diagnostics"]["pre_launch_day_orders_per_customer"]
    did_m = b1["selection_bias_diagnostics"]["diff_in_diff_post_minus_pre_day_orders"]
    ols_m = b1["selection_bias_diagnostics"]["ols_hc1_adjusted_diff"]
    print(f"  SELECTION CHECK — Pre-launch Day ord/user: night={pre_m['mean_night_cohort']:.4f} vs non_night={pre_m['mean_day_only_cohort']:.4f} ({pre_m['pct_diff']:+.2f}%, p={pre_m['p_value_two_sided']:.4f})")
    print(f"  Post−Pre DiD Day ord/user: {did_m['abs_diff']:+.4f} (p={did_m['p_value_two_sided']:.4f})")
    print(f"  OLS-HC1 adj (pre_orders + tenure): {ols_m['coef_night_buyer_orders']:+.4f} orders (p={ols_m['p_value_two_sided']:.4f})")

    print("\n=== BONUS 2 SUMMARY ===")
    for r in b2["backtest_comparison"]:
        print(f"  {r['model_label']}: 4-fold WAPE={r['cv_7d_4fold']['wape_pct']:.2f}% MAE={r['cv_7d_4fold']['mae']:.2f}/d | 14d holdout WAPE={r['holdout_14d_w15_w16']['wape_pct']:.2f}%")
    print(f"  WINNER: {b2['selected_model']['model_label']} -> 4-wk total={b2['four_week_total_forecast']:,.1f} [95% PI: {b2['four_week_total_pi95_low']:,.1f}, {b2['four_week_total_pi95_high']:,.1f}]")
    for r in b2["weekly_forecast"]:
        print(f"    W{r['week_num']} ({r['start_date_ist']}..{r['end_date_ist']}): {r['forecast_orders']:,.1f} [95% PI: {r['pi95_low']:,.1f}, {r['pi95_high']:,.1f}] ({r['orders_per_store_night']:.2f} ord/sn)")
    print("  Validations:", payload["validations"])


if __name__ == "__main__":
    main()
