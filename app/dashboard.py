"""The 00:00 IST Ledger — Complete Competition Dashboard.

Information architecture (ZERO repeated charts across pages; 15 unique charts):
  - Page 1: Executive Overview (≤4 KPIs, compact Night/Day snapshot, decision callout)
  - Page 2: Unit Economics & Cities (waterfall, M2 heatmap, cost stack, break-even, drill-down)
  - Page 3: Experiment & Novelty (M4 KPIs, novelty decay, lift vs CM, city forest, 10-row checks)
  - Page 4: Official vs Scenarios (baseline vs refund sensitivities & static ₹25-fee scenario)
  - Page 5: Trends, Q1–Q12 & Audit (M5 Explorer, M3 SQL table, M1 Audit, EDA, M6 Memo, M7 AI)
  - Page 6: Growth Intelligence & Forecast (Bonus 1 Night-to-Day cohort + Bonus 2 4-week forecast)
  - Floating Widget (every page): Ask Ledger (Bonus 3 deterministic, data-grounded assistant)
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from charts import (
    chart_bonus_backtest,
    chart_bonus_forecast,
    chart_bonus_night_to_day,
    chart_city_cost_stack,
    chart_city_lift_forest,
    chart_exec_night_day_snapshot,
    chart_hourly_ist,
    chart_lift_vs_margin,
    chart_m2_heatmap,
    chart_night_margin_bridge,
    chart_orders_vs_breakeven,
    chart_overall_scenario_delta,
    chart_scenario_comparison,
    chart_weekly_novelty,
    chart_weekly_orders_16w,
)
from components import (
    fmt_inr,
    fmt_inr_compact,
    fmt_p_value,
    fmt_pct,
    night_owl_emblem_svg,
    render_footer,
    render_ask_ledger_widget,
    render_glossary,
    render_hero,
    render_insight,
    render_kpi_strip,
    render_micro_strip,
    render_scope_banner,
    render_section_header,
)
from data_loader import load_verified_reports
from theme import get_custom_css, register_altair_theme

st.set_page_config(
    page_title="The 00:00 IST Ledger · Zippto Night Owl",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

register_altair_theme()
st.markdown(get_custom_css(), unsafe_allow_html=True)

data = load_verified_reports()
ue = data["unit_economics"]
ex = data["experiment_results"]
bm = data["business_metrics"]
ed = data["eda_metrics"]
audit = data["cleaning_audit"]
static_scen = data["static_fee_scenarios"]
bonus = data["bonus_analyses"]
cube_meta = data["dashboard_cube_meta"]
cube_df: pd.DataFrame = data["cube"]
m2_df: pd.DataFrame = data["margin_m2"]

q2_overall = bm["questions"]["Q2"]["overall"]
q3 = bm["questions"]["Q3"]
q5 = bm["questions"]["Q5"]
q9 = bm["questions"]["Q9"]
q6_night = ue["Q6"]["night"]
q6_day = ue["Q6"]["day"]
q6_be = float(ue["Q6"]["breakeven_orders_per_store_night_current_mix"])
sn_cal = ue["store_night_calendar"]
q7_cities = ue["Q7"]["cities_ranked_worst_to_best"]
q12 = ex["Q12_primary_itt"]
econ_imp = ex["economic_impact_per_assigned_user"]
var_cm_user = econ_imp["night_variable_cm_per_user"]
weekly_nov = ex["novelty_effect"]["weekly_w9_to_w16"]
early_nov = ex["novelty_effect"]["early_w9_to_w12"]
late_nov = ex["novelty_effect"]["late_w13_to_w16"]
m4_supp = cube_meta["m4_supplemental_metrics"]

avg_orders_sn = q6_night["delivered_orders"] / sn_cal["total_eligible_store_nights"]
be_gap = avg_orders_sn - q6_be
worst_row = q7_cities[0]
best_row = q7_cities[-1]
w9_lift = float(weekly_nov[0]["pct_lift"])
w16_lift = float(weekly_nov[-1]["pct_lift"])
w16_p = float(weekly_nov[-1]["p_value_two_sided"])


def render_filter_note(text: str) -> None:
    st.markdown(f'<div class="filter-scope-note"><strong>Filter scope:</strong> {text}</div>', unsafe_allow_html=True)


def resolve_exact_repeat(city_sel: str, band_sel: str, grp_sel: str, wk_range: tuple[int, int]) -> tuple[str, str]:
    """Return precomputed exact repeat rate when single-dimension slice matches; never fabricate."""
    rep = cube_meta["exact_repeat_rates"]
    if wk_range != (9, 16):
        return ("N/A (sub-window)", "Distinct-user repeat rate not stored per week")
    dims = (city_sel != "All Cities", band_sel != "All Bands", grp_sel != "All Groups")
    if dims == (False, False, False):
        r = rep["overall_post_launch"]
        return (fmt_pct(r["repeat_rate_pct"]), f"{r['buyers_ge2']:,} / {r['buyers_ge1']:,} buyers (≥2 orders)")
    if dims == (False, True, False):
        r = rep["by_band"][band_sel]
        return (fmt_pct(r["repeat_rate_pct"]), f"{r['buyers_ge2']:,} / {r['buyers_ge1']:,} buyers")
    if dims == (True, False, False):
        r = rep["by_city_all_bands"][city_sel]
        return (fmt_pct(r["repeat_rate_pct"]), f"{r['buyers_ge2']:,} / {r['buyers_ge1']:,} buyers")
    if dims == (False, False, True):
        r = rep["by_group_all_bands"][grp_sel]
        return (fmt_pct(r["repeat_rate_pct"]), f"{r['buyers_ge2']:,} / {r['buyers_ge1']:,} buyers")
    if dims == (True, True, False) and band_sel == "Night (00–03 IST)":
        r = rep["by_city_night"][city_sel]
        return (fmt_pct(r["repeat_rate_pct"]), f"{r['buyers_ge2']:,} / {r['buyers_ge1']:,} night buyers")
    if dims == (False, True, True) and band_sel == "Night (00–03 IST)":
        r = rep["by_group_night"][grp_sel]
        return (fmt_pct(r["repeat_rate_pct"]), f"{r['buyers_ge2']:,} / {r['buyers_ge1']:,} night buyers")
    return ("Multi-filter", "Non-additive across distinct users")


def filter_cube(city_sel: str, band_sel: str, grp_sel: str, wk_range: tuple[int, int]) -> pd.DataFrame:
    sub = cube_df.loc[(cube_df["week_num"] >= wk_range[0]) & (cube_df["week_num"] <= wk_range[1])].copy()
    if city_sel != "All Cities":
        sub = sub.loc[sub["city"] == city_sel]
    if band_sel != "All Bands":
        sub = sub.loc[sub["hour_band"] == band_sel]
    if grp_sel != "All Groups":
        sub = sub.loc[sub["experiment_group"] == grp_sel]
    return sub


# ---------------------------------------------------------------------------
# Sidebar — Navigation + M5 Working Global Filters
# ---------------------------------------------------------------------------
PAGES = [
    "Executive Overview",
    "Unit Economics & Cities",
    "Experiment & Novelty",
    "Official vs Scenarios",
    "Trends, Q1–Q12 & Audit",
    "Growth Intelligence & Forecast",
]

with st.sidebar:
    st.markdown(
        f"""
        <div class="nav-brand">
            {night_owl_emblem_svg(32)}
            <div>
                <div class="nav-brand-title">The 00:00 IST Ledger</div>
                <div class="nav-brand-sub">Zippto Night Owl</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio("Navigation", PAGES, index=0, label_visibility="collapsed")

    st.markdown("<hr style='border:0;border-top:1px solid rgba(131,220,224,0.14);margin:0.7rem 0;'>", unsafe_allow_html=True)
    st.markdown('<div class="nav-caption">Global Slice Filters (M5)</div>', unsafe_allow_html=True)

    sel_city = st.selectbox("City", ["All Cities"] + cube_meta["cities"], index=0)
    sel_band = st.selectbox("Hour Band", ["All Bands"] + cube_meta["hour_bands"], index=0)
    sel_group = st.selectbox("Experiment Group", ["All Groups"] + cube_meta["experiment_groups"], index=0)
    sel_weeks = st.slider("Post-Launch Weeks", min_value=9, max_value=16, value=(9, 16), step=1)

    st.markdown("<hr style='border:0;border-top:1px solid rgba(131,220,224,0.14);margin:0.7rem 0;'>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="sidebar-meta">
            <div style="color:#E8BC83;font-weight:600;font-size:0.69rem;letter-spacing:0.06em;text-transform:uppercase;margin-bottom:0.2rem;">
                Official Model · Locked
            </div>
            Formula: <code>cost_sheet.json</code><br/>
            Post-launch: 28 Sep – 22 Nov 2026<br/>
            Full ledger: 03 Aug – 22 Nov 2026<br/>
            Store-nights: <strong style="color:#F1F5F4;">{sn_cal["total_eligible_store_nights"]}</strong> ({sn_cal["night_enabled_stores"]} × {sn_cal["post_launch_nights"]})<br/>
            Assigned users: <strong style="color:#F1F5F4;">{q12["assigned_users_total"]:,}</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )

f_cube = filter_cube(sel_city, sel_band, sel_group, sel_weeks)
has_filter = (sel_city != "All Cities") or (sel_band != "All Bands") or (sel_group != "All Groups") or (sel_weeks != (9, 16))
filter_badge = f"{sel_city} · {sel_band} · {sel_group} · W{sel_weeks[0]}–W{sel_weeks[1]}"


def render_m5_slice_strip() -> None:
    """Display exact M5 metrics for the active global filter slice."""
    ord_sum = int(f_cube["delivered_orders"].sum())
    if ord_sum == 0:
        st.warning("No orders match the current filter combination.")
        return
    gross_gmv = float(f_cube["gross_gmv_inr"].sum())
    net_gmv = float(f_cube["net_gmv_inr"].sum())
    aov = gross_gmv / ord_sum
    on_time_pct = 100.0 * float(f_cube["on_time_orders"].sum()) / ord_sum
    var_cm = float(f_cube["variable_cm_inr"].sum())
    n_wks = sel_weeks[1] - sel_weeks[0] + 1
    if sel_band == "Night (00–03 IST)" and sel_group == "All Groups":
        sn_map = cube_meta["eligible_store_nights_by_city"]
        sn_full = sn_map[sel_city] if sel_city != "All Cities" else sum(sn_map.values())
        fixed_cost = (sn_full * (n_wks / 8.0)) * float(cube_meta["fixed_cost_per_store_night_inr"])
        cm_val = (var_cm - fixed_cost) / ord_sum
        cm_label = "CM / Order (incl. Fixed)"
        cm_sub = f"Total {fmt_inr_compact(var_cm - fixed_cost)} (fixed {fmt_inr_compact(fixed_cost)})"
    else:
        cm_val = var_cm / ord_sum
        cm_label = "Variable CM / Order"
        cm_sub = "Excl. fixed night store cost (select Night + All Groups)"
    rep_val, rep_sub = resolve_exact_repeat(sel_city, sel_band, sel_group, sel_weeks)

    render_kpi_strip(
        [
            {"label": "Orders", "value": f"{ord_sum:,}", "sub": f"W{sel_weeks[0]}–W{sel_weeks[1]} · {sel_city}", "tone": "default"},
            {"label": "Net GMV", "value": fmt_inr_compact(net_gmv), "sub": f"Gross {fmt_inr_compact(gross_gmv)}", "tone": "teal"},
            {"label": "AOV (Gross GMV)", "value": fmt_inr(aov), "sub": f"{sel_band}", "tone": "default"},
            {"label": cm_label, "value": fmt_inr(cm_val, signed=True), "sub": cm_sub, "tone": "negative" if cm_val < 0 else "teal"},
        ]
    )
    st.markdown('<div style="height:0.5rem;"></div>', unsafe_allow_html=True)
    render_micro_strip(
        [
            {"label": "On-Time %", "value": fmt_pct(on_time_pct), "sub": f"{int(f_cube['on_time_orders'].sum()):,} / {ord_sum:,} within SLA", "tone": "teal"},
            {"label": "Repeat Rate", "value": rep_val, "sub": rep_sub, "tone": "gold"},
            {"label": "Refund Rate (GMV)", "value": fmt_pct(100.0 * float(f_cube["refunded_gmv_inr"].sum()) / gross_gmv), "sub": f"{int(f_cube['refund_orders'].sum()):,} refunded orders", "tone": "default"},
        ]
    )


# ---------------------------------------------------------------------------
# PAGE 1 — EXECUTIVE OVERVIEW (4 KPIs + 1 summary chart + CFO decision)
# ---------------------------------------------------------------------------
if page == "Executive Overview":
    render_hero(
        title="The 00:00 IST Ledger",
        subtitle=(
            "Executive decision summary for Zippto Night Owl (00:00–03:59 IST). "
            "Determines whether midnight grocery delivery covers operating costs and whether free delivery creates durable demand."
        ),
        pills=[
            ("Post-Launch · 28 Sep – 22 Nov 2026 IST", "ledger-pill-teal"),
            ("Official cost_sheet.json · Q1–Q12 Verified", "ledger-pill-gold"),
        ],
    )
    render_glossary([("CM", "Contribution margin"), ("GMV", "Gross merchandise value"), ("ITT", "Original group assignment"), ("Break-even", "Zero contribution margin")])
    if has_filter:
        render_filter_note(
            f"Headline KPIs below are locked full-period official benchmarks. "
            f"Active slice <code>{html.escape(filter_badge)}</code> is live on <strong>Page 5 → Explorer &amp; Drill-Down (M5)</strong> "
            f"and filters the M2 view on <strong>Page 2</strong>."
        )

    render_kpi_strip(
        [
            {
                "label": "Night CM / Order (Q6)",
                "value": fmt_inr(q6_night["per_order"]["contribution_margin_inr"]),
                "sub": f"Total {fmt_inr_compact(q6_night['total_contribution_margin_inr'])} · {q6_night['delivered_orders']:,} orders",
                "tone": "negative",
            },
            {
                "label": "Net GMV Since Launch (Q2)",
                "value": fmt_inr_compact(q2_overall["net_gmv_inr"]),
                "sub": f"{q2_overall['delivered_orders']:,} delivered · Day + Night",
                "tone": "teal",
            },
            {
                "label": "Order Lift · 8-Wk ITT (Q12)",
                "value": fmt_pct(q12["pct_lift"], signed=True),
                "sub": f"p = {fmt_p_value(q12['p_value_two_sided'])} · Fades to {w16_lift:+.2f}% in W16",
                "tone": "gold",
            },
            {
                "label": "Night Var CM / User (Q12)",
                "value": f"{fmt_inr(var_cm_user['abs_diff'], signed=True)} ({fmt_pct(var_cm_user['pct_lift'])})",
                "sub": f"{fmt_inr(var_cm_user['mean_treatment'])} vs {fmt_inr(var_cm_user['mean_control'])} · Excl. fixed",
                "tone": "negative",
            },
        ]
    )

    st.markdown(
        f"""
        <div class="decision-callout">
            <div class="decision-callout-tag">CFO Recommendation · Answering Cash Burn vs Habit</div>
            <div class="decision-callout-title">Retain Night Owl selectively, end universal free delivery at night, restore the ₹25 delivery fee, and consolidate Hyderabad &amp; Gurugram night-store capacity.</div>
            <p class="decision-callout-body">CFO is right on cash burn ({fmt_inr(q6_night["per_order"]["contribution_margin_inr"])}/order after fixed costs); Growth's habit thesis faded by Week 16 ({w16_lift:+.2f}% lift, NS). Hold store expansion until hubs clear {q6_be:.2f} orders/store-night (actual {avg_orders_sn:.2f}).</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_section_header("Business Health Summary", "Compact Night vs Day snapshot · See Pages 2–6 & Ask Ledger for deep dives")
    render_micro_strip(
        [
            {"label": "Night Order Share (Q3)", "value": fmt_pct(q3["night_share_pct"]), "sub": f"{q3['night_orders']:,} of {q3['total_orders_since_launch']:,} orders", "tone": "default"},
            {"label": "On-Time SLA % (Q5)", "value": f"{fmt_pct(q5['night']['on_time_pct'])} vs {fmt_pct(q5['day']['on_time_pct'])}", "sub": "Night (15m SLA) vs Day (10m SLA)", "tone": "teal"},
            {"label": "Refund Rate % (Q9)", "value": f"{fmt_pct(q9['night']['refund_rate_pct'])} vs {fmt_pct(q9['day']['refund_rate_pct'])}", "sub": "Night vs Day (parent-order cohort)", "tone": "gold"},
        ]
    )
    with st.container(border=True):
        st.altair_chart(chart_exec_night_day_snapshot(q6_night["per_order"], q6_day["per_order"]), use_container_width=True)
        render_insight(
            f"Night orders generate {fmt_inr(q6_night['per_order']['variable_cm_before_fixed_inr'], signed=True)} in variable margin "
            f"but fall {fmt_inr(abs(q6_night['per_order']['contribution_margin_inr']))}/order short once ₹70.23/order fixed night-store costs are applied, trailing Day by ₹118.70/order."
        )

    render_section_header("Key Findings & Growth vs Profitability Trade-Off", "Navigate to Pages 2–6 & floating Ask Ledger for evidence, SQL & bonuses")
    st.markdown(
        f"""
        <div class="brief-grid">
            <div class="brief-item brief-item-negative">
                <div class="brief-q brief-q-neg">1 · Fixed Costs Drive the Loss (Page 2)</div>
                <div class="brief-a">Variable margin is positive (<strong>{fmt_inr(q6_night["per_order"]["variable_cm_before_fixed_inr"])}/ord</strong>),
                but fixed night-store cost (<strong>{fmt_inr(q6_night["per_order"]["fixed_night_store_cost_inr"])}/ord</strong>) pushes total Night CM to
                <strong>{fmt_inr(q6_night["total_contribution_margin_inr"])}</strong>.</div>
            </div>
            <div class="brief-item brief-item-gold">
                <div class="brief-q brief-q-gold">2 · City Density Separates Winners (Page 2)</div>
                <div class="brief-a"><strong>{best_row["city"]} ({fmt_inr(best_row["cm_per_order_inr"])})</strong> nears break-even at 44.96 ord/night, while
                <strong>{worst_row["city"]} ({fmt_inr(worst_row["cm_per_order_inr"])})</strong> absorbs double the fixed cost per order at 22.59 ord/night.</div>
            </div>
            <div class="brief-item brief-item-negative">
                <div class="brief-q brief-q-neg">3 · Subsidy Lift Was Transient (Page 3)</div>
                <div class="brief-a">Free delivery lifted W9 orders <strong>{w9_lift:+.2f}%</strong>, then decayed to <strong>{w16_lift:+.2f}%</strong> by W16 (NS),
                cutting 8-week night variable CM by <strong>{fmt_inr(var_cm_user["abs_diff"])}/assigned user</strong>.</div>
            </div>
            <div class="brief-item">
                <div class="brief-q">4 · Forecast &amp; Risks (Pages 4 &amp; 6)</div>
                <div class="brief-a">W17–W20 forecast sits at <strong>31.72 ord/store-night</strong> — still below break-even (47.22).
                Price elasticity after restoring ₹25 and elevated night cancellations (4.10% vs 2.49% Day) remain key watch items.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# PAGE 2 — UNIT ECONOMICS & CITIES (M2 + Q6 + Q7 · Unique P&L forensics)
# ---------------------------------------------------------------------------
elif page == "Unit Economics & Cities":
    render_hero(
        title="Unit Economics & Cities",
        subtitle="Revenue-to-contribution-margin waterfall (Q6), City × Hour-Band heatmap (M2), fixed vs variable cost stack, break-even analysis, and city drill-down.",
        pills=[("Official cost_sheet.json", "ledger-pill-gold"), ("896 Eligible Store-Nights", "ledger-pill-teal")],
    )
    render_glossary([("CM", "Contribution margin"), ("Break-even", "Zero contribution margin"), ("Fixed cost", "₹2,300/store-night"), ("Variable cost", "Rider + packaging")])
    render_filter_note(
        f"<strong>City ({html.escape(sel_city)})</strong> and <strong>Hour Band ({html.escape(sel_band)})</strong> filter the M2 Heatmap &amp; Table below. "
        "Q6/Q7 waterfall, cost stack, break-even, and reconciliation table show full 56-day post-launch Night benchmarks (0 zero-order store-nights)."
    )

    render_kpi_strip(
        [
            {"label": "Night Net Rev / Order", "value": fmt_inr(q6_night["per_order"]["net_revenue_inr"]), "sub": f"Goods 22% {fmt_inr(q6_night['per_order']['goods_margin_22pct_inr'])} + Fee {fmt_inr(q6_night['per_order']['delivery_fee_revenue_inr'])}", "tone": "teal"},
            {"label": "Night Fixed Cost / Order", "value": fmt_inr(q6_night["per_order"]["fixed_night_store_cost_inr"]), "sub": f"{fmt_inr_compact(sn_cal['total_fixed_night_cost_inr'])} across {sn_cal['total_eligible_store_nights']} nights", "tone": "negative"},
            {"label": "Break-Even Orders / SN", "value": f"{q6_be:.2f}", "sub": f"Actual {avg_orders_sn:.2f} ({be_gap:+.2f} gap)", "tone": "gold"},
            {"label": "Day CM / Order (Q6)", "value": fmt_inr(q6_day["per_order"]["contribution_margin_inr"], signed=True), "sub": f"Total {fmt_inr_compact(q6_day['total_contribution_margin_inr'])} (no night fixed)", "tone": "teal"},
        ]
    )

    render_section_header("Night Revenue-to-Contribution-Margin Waterfall", "Exact Q6 per-order build-up from official cost_sheet.json")
    with st.container(border=True):
        st.altair_chart(chart_night_margin_bridge(q6_night["per_order"]), use_container_width=True)
        render_insight(
            f"Night orders earn {fmt_inr(q6_night['per_order']['variable_cm_before_fixed_inr'], signed=True)} after rider (₹58.00) and packaging (₹7.00), "
            f"but the ₹70.23/order fixed store burden flips final contribution margin to {fmt_inr(q6_night['per_order']['contribution_margin_inr'])}/order."
        )

    render_section_header("City × Hour-Band Margin Heatmap & Cost Structure (M2)", "00–03 IST Night (₹58 rider) · 22–23 IST Shoulder (₹42) · 06–21 IST Core (₹34)")
    m2_view = m2_df.copy()
    if sel_city != "All Cities":
        m2_view = m2_view.loc[m2_view["city"] == sel_city]
    if sel_band != "All Bands":
        m2_view = m2_view.loc[m2_view["hour_band"] == sel_band]

    with st.container(border=True):
        st.altair_chart(chart_m2_heatmap(m2_view), use_container_width=True)
        render_insight(
            "Every city stays strongly positive during Day Core (₹97.30–₹98.46/ord) and Day Shoulder (₹77.77–₹83.14/ord), confirming losses are strictly isolated to the Night (00–03 IST) window."
        )
    st.markdown('<div style="height:0.55rem;"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.altair_chart(chart_city_cost_stack(q7_cities), use_container_width=True)
        render_insight(
            "Per-order net revenue (~₹112–₹115) and variable costs (₹65) are nearly identical across cities; fixed store cost per order doubles from Bengaluru (₹51.16) to Hyderabad (₹101.80)."
        )

    render_section_header("Break-Even Analysis & City Drill-Down (Q7)", "All 4 cities have 4 night-enabled stores × 56 nights = 224 store-nights")
    with st.container(border=True):
        st.altair_chart(chart_orders_vs_breakeven(q7_cities, q6_be), use_container_width=True)
        render_insight(
            f"No city currently clears the {q6_be:.2f} orders/store-night break-even threshold, though Bengaluru (44.96) sits only 2.26 orders/store-night away while Hyderabad trails by 24.62."
        )

    tab_q7, tab_m2, tab_drill = st.tabs(["Q7 Reconciliation Table", "M2 City × Hour-Band Table", "City Financial Drill-Down"])
    with tab_q7:
        rows_html = []
        for row in q7_cities:
            tr_cls = ' class="row-highlight"' if sel_city != "All Cities" and row["city"] == sel_city else ""
            rows_html.append(
                f"<tr{tr_cls}><td>{row['rank_worst_to_best']}</td><td><strong>{html.escape(row['city'])}</strong></td>"
                f"<td class='num'>{row['delivered_orders']:,}</td><td class='num'>{row['avg_orders_per_store_night']:.2f}</td>"
                f"<td class='num'>{fmt_inr(row['net_revenue_inr'], 0)}</td><td class='num'>{fmt_inr(row['variable_costs_total_inr'], 0)}</td>"
                f"<td class='num'>{fmt_inr(row['fixed_night_store_cost_inr'], 0)}</td>"
                f"<td class='num neg-text'>{fmt_inr(row['total_contribution_margin_inr'])}</td>"
                f"<td class='num neg-text'>{fmt_inr(row['cm_per_order_inr'])}</td></tr>"
            )
        rows_html.append(
            f"<tr class='row-total'><td>—</td><td>Total (Q6)</td>"
            f"<td class='num'>{q6_night['delivered_orders']:,}</td><td class='num'>{avg_orders_sn:.2f}</td>"
            f"<td class='num'>{fmt_inr(q6_night['net_revenue_inr'], 0)}</td><td class='num'>{fmt_inr(q6_night['variable_costs_total_inr'], 0)}</td>"
            f"<td class='num'>{fmt_inr(q6_night['fixed_night_store_cost_inr'], 0)}</td>"
            f"<td class='num neg-text'>{fmt_inr(q6_night['total_contribution_margin_inr'])}</td>"
            f"<td class='num neg-text'>{fmt_inr(q6_night['per_order']['contribution_margin_inr'])}</td></tr>"
        )
        st.markdown(
            f'<div class="ledger-table-wrap"><table class="ledger-table"><thead><tr>'
            f'<th>Rank</th><th>City</th><th class="num">Orders</th><th class="num">Ord/Night</th>'
            f'<th class="num">Net Rev</th><th class="num">Var Costs</th><th class="num">Fixed</th>'
            f'<th class="num">Total CM</th><th class="num">CM / Ord</th></tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody></table></div>',
            unsafe_allow_html=True,
        )

    with tab_m2:
        m2_display = m2_view[
            ["city", "hour_band", "delivered_orders", "net_revenue_inr", "rider_cost_inr", "packaging_cost_inr", "variable_cm_inr", "fixed_night_store_cost_inr", "total_cm_inr", "cm_per_order_inr", "on_time_pct", "refund_rate_pct"]
        ].copy()
        st.dataframe(
            m2_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "city": "City",
                "hour_band": "Hour Band",
                "delivered_orders": st.column_config.NumberColumn("Orders", format="%d"),
                "net_revenue_inr": st.column_config.NumberColumn("Net Rev (₹)", format="₹%.0f"),
                "rider_cost_inr": st.column_config.NumberColumn("Rider (₹)", format="₹%.0f"),
                "packaging_cost_inr": st.column_config.NumberColumn("Pkg (₹)", format="₹%.0f"),
                "variable_cm_inr": st.column_config.NumberColumn("Var CM (₹)", format="₹%.0f"),
                "fixed_night_store_cost_inr": st.column_config.NumberColumn("Fixed (₹)", format="₹%.0f"),
                "total_cm_inr": st.column_config.NumberColumn("Total CM (₹)", format="₹%.2f"),
                "cm_per_order_inr": st.column_config.NumberColumn("CM / Ord (₹)", format="₹%.2f"),
                "on_time_pct": st.column_config.NumberColumn("On-Time %", format="%.2f%%"),
                "refund_rate_pct": st.column_config.NumberColumn("Refund %", format="%.2f%%"),
            },
        )

    with tab_drill:
        city_opts = [c["city"] for c in q7_cities]
        default_idx = city_opts.index(sel_city) if sel_city in city_opts else 0
        pick = st.selectbox("Select city to inspect Night unit economics", city_opts, index=default_idx, key="p2_city_drill")
        row = next(c for c in q7_cities if c["city"] == pick)
        po = row["per_order"]
        render_micro_strip(
            [
                {"label": f"{pick} · Var CM / Ord", "value": fmt_inr(po["variable_cm_before_fixed_inr"], signed=True), "sub": f"Net rev {fmt_inr(po['net_revenue_inr'])} − Var cost {fmt_inr(po['rider_cost_inr'] + po['packaging_cost_inr'])}", "tone": "gold"},
                {"label": f"{pick} · Fixed / Ord", "value": fmt_inr(po["fixed_night_store_cost_inr"]), "sub": f"₹5,15,200 ÷ {row['delivered_orders']:,} orders", "tone": "negative"},
                {"label": f"{pick} · Orders / SN", "value": f"{row['avg_orders_per_store_night']:.2f}", "sub": f"{row['avg_orders_per_store_night'] - q6_be:+.2f} vs {q6_be:.2f} break-even", "tone": "teal" if row["avg_orders_per_store_night"] >= 38 else "negative"},
            ]
        )
        m2_c = m2_df.loc[m2_df["city"] == pick, ["hour_band", "delivered_orders", "cm_per_order_inr", "on_time_pct", "refund_rate_pct"]]
        st.dataframe(m2_c, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 3 — EXPERIMENT & NOVELTY (M4 + Q12 · Pure causal inference)
# ---------------------------------------------------------------------------
elif page == "Experiment & Novelty":
    render_hero(
        title="Experiment & Novelty Readout",
        subtitle="Intention-to-treat causal evaluation (M4): randomization & fee compliance, conversion, frequency, AOV, variable CM per assigned user, confidence intervals, and W9–W16 novelty decay.",
        pills=[("ITT · n = 42,000 Assigned Users", "ledger-pill-teal"), ("100% Treatment Fee Compliance", "ledger-pill-gold")],
    )
    render_glossary([("ITT", "Original group assignment"), ("SRM", "Split-ratio check"), ("CI", "Confidence interval"), ("P-value", "Evidence against null"), ("Novelty decay", "Initial effect fading"), ("Frequency", "Orders per user")])
    render_filter_note(
        "Experiment ITT estimates are <strong>locked across all 42,000 assigned users</strong> (including zero-order customers) "
        "to preserve randomization validity. Sidebar filters do not subset ITT tables or confidence intervals."
    )

    aov_eff = m4_supp["night_aov_effect_cluster_robust"]
    ext = ex["margin_decomposition"]["extensive_margin_any_night_order"]
    inten = ex["margin_decomposition"]["intensive_margin_orders_among_buyers"]
    ref22_u = m4_supp["night_var_cm_ref22_per_user"]
    rc = ex["randomization_checks"]
    adj1 = ex["covariate_adjusted_sensitivity"]["model_pre_active_and_tenure"]
    adj2 = ex["covariate_adjusted_sensitivity"]["model_pre_active_tenure_and_pre_orders"]

    render_kpi_strip(
        [
            {"label": "Conversion (≥1 Night Ord)", "value": fmt_pct(ext["pct_lift"], signed=True), "sub": f"{ext['mean_treatment']*100:.2f}% vs {ext['mean_control']*100:.2f}% (p={ext['p_value_two_sided']:.4f} NS)", "tone": "default"},
            {"label": "Frequency (Orders / Buyer)", "value": fmt_pct(inten["pct_lift"], signed=True), "sub": f"{inten['mean_treatment']:.2f} vs {inten['mean_control']:.2f} (p={fmt_p_value(inten['p_value_two_sided'])})", "tone": "teal"},
            {"label": "Night AOV (Clustered SE)", "value": fmt_pct(aov_eff["pct_lift"], signed=True), "sub": f"{fmt_inr(aov_eff['abs_diff'], signed=True)} (p={aov_eff['p_value_two_sided']:.4f} NS)", "tone": "gold"},
            {"label": "Week 16 Lift Residual", "value": fmt_pct(w16_lift, signed=True), "sub": f"Down from {w9_lift:+.2f}% in W9 (p={fmt_p_value(w16_p)} NS)", "tone": "negative"},
        ]
    )

    render_section_header("Weekly Novelty Decay (W9–W16)", "Early half vs late half shows treatment effect fading to zero")
    render_micro_strip(
        [
            {"label": "Early Half (W9–W12)", "value": fmt_pct(early_nov["pct_lift"], signed=True), "sub": f"95% CI [{early_nov['pct_lift_delta_ci95_low']:+.2f}%, {early_nov['pct_lift_delta_ci95_high']:+.2f}%]", "tone": "teal"},
            {"label": "Late Half (W13–W16)", "value": fmt_pct(late_nov["pct_lift"], signed=True), "sub": f"95% CI [{late_nov['pct_lift_delta_ci95_low']:+.2f}%, {late_nov['pct_lift_delta_ci95_high']:+.2f}%]", "tone": "gold"},
            {"label": "Var CM / User (−22% Ref Adj.)", "value": fmt_pct(ref22_u["pct_change"]), "sub": f"Official {fmt_pct(var_cm_user['pct_lift'])} ({fmt_inr(var_cm_user['abs_diff'], signed=True)}) · Adj {fmt_inr(ref22_u['abs_diff'], signed=True)}", "tone": "negative"},
        ]
    )
    with st.container(border=True):
        st.altair_chart(chart_weekly_novelty(weekly_nov), use_container_width=True)
        render_insight(
            f"Weekly free-delivery lift dropped steadily from {w9_lift:+.2f}% in Week 9 to {w16_lift:+.2f}% by Week 16 (p = {w16_p:.4f}), leaving no statistically significant lift by the end of the test."
        )

    render_section_header("Volume Gain vs Margin Loss & City Lift Subgroup", "Bootstrap & OLS-HC1 confirm primary ITT robustness")
    with st.container(border=True):
        st.altair_chart(chart_lift_vs_margin(econ_imp, q12), use_container_width=True)
        render_insight(
            f"Waiving the ₹25 fee lifted Night orders by {q12['pct_lift']:+.2f}% and GMV by {econ_imp['night_gmv_per_user']['pct_lift']:+.2f}%, yet destroyed {fmt_inr(abs(var_cm_user['abs_diff']))}/assigned user ({var_cm_user['pct_lift']:.2f}%) in 8-week variable CM."
        )
    st.markdown('<div style="height:0.55rem;"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.altair_chart(chart_city_lift_forest(ex["city_level_lift"]), use_container_width=True)
        render_insight(
            "Positive point estimates appear in all four cities, with statistically significant lifts in Gurugram, Mumbai, and Bengaluru, while Hyderabad's confidence interval crosses zero (p = 0.0557)."
        )

    render_section_header("Randomization, Fee Compliance & Balance Checks (M4)", "All 42,000 assigned users including zero-order customers")
    checks_df = pd.DataFrame(
        [
            {"Check": "SRM (50/50 split)", "Treatment": f"{q12['assigned_users_free_delivery']:,}", "Control": f"{q12['assigned_users_control']:,}", "Stat": f"χ² = {rc['srm_chi2']:.4f}", "p-value": fmt_p_value(rc["srm_p_value"]), "Assessment": "Pass (balanced)"},
            {"Check": "City Mix (df=3)", "Treatment": "4 cities", "Control": "4 cities", "Stat": f"χ² = {rc['city_chi2_stat']:.4f}", "p-value": fmt_p_value(rc["city_chi2_p_value"]), "Assessment": "Pass (balanced)"},
            {"Check": "Fee Compliance (Night)", "Treatment": f"{q12['total_post_launch_night_orders_free_delivery']:,} @ ₹0", "Control": f"{q12['total_post_launch_night_orders_control']:,} @ ₹25", "Stat": "0 unassigned", "p-value": "—", "Assessment": "Pass (100% exact)"},
            {"Check": "Pre-launch Orders/User", "Treatment": f"{rc['pre_launch_orders_per_user']['mean_treatment']:.4f}", "Control": f"{rc['pre_launch_orders_per_user']['mean_control']:.4f}", "Stat": f"t = {rc['pre_launch_orders_per_user']['t_stat']:.4f}", "p-value": fmt_p_value(rc["pre_launch_orders_per_user"]["p_value_two_sided"]), "Assessment": "Pass (balanced)"},
            {"Check": "Pre-launch GMV/User", "Treatment": fmt_inr(rc['pre_launch_gmv_per_user']['mean_treatment']), "Control": fmt_inr(rc['pre_launch_gmv_per_user']['mean_control']), "Stat": f"t = {rc['pre_launch_gmv_per_user']['t_stat']:.4f}", "p-value": fmt_p_value(rc["pre_launch_gmv_per_user"]["p_value_two_sided"]), "Assessment": "Pass (balanced)"},
            {"Check": "Signup Tenure (days)", "Treatment": f"{rc['signup_tenure_days']['mean_treatment']:.2f}", "Control": f"{rc['signup_tenure_days']['mean_control']:.2f}", "Stat": f"t = {rc['signup_tenure_days']['t_stat']:.4f}", "p-value": fmt_p_value(rc["signup_tenure_days"]["p_value_two_sided"]), "Assessment": "Modest diff (adjusted)"},
            {"Check": "Pre-launch Active %", "Treatment": f"{rc['pre_launch_active_pct']['mean_treatment']*100:.2f}%", "Control": f"{rc['pre_launch_active_pct']['mean_control']*100:.2f}%", "Stat": f"t = {rc['pre_launch_active_pct']['t_stat']:.4f}", "p-value": fmt_p_value(rc["pre_launch_active_pct"]["p_value_two_sided"]), "Assessment": "Modest diff (adjusted)"},
            {"Check": "Adj. Lift (active+tenure)", "Treatment": fmt_pct(adj1["implied_pct_lift_vs_control_mean"], signed=True), "Control": "—", "Stat": f"t = {adj1['ols_hc1']['treated']['t_stat']:.4f}", "p-value": fmt_p_value(adj1["ols_hc1"]["treated"]["p_value_two_sided"]), "Assessment": "Consistent w/ ITT"},
            {"Check": "Adj. Lift (+pre_orders)", "Treatment": fmt_pct(adj2["implied_pct_lift_vs_control_mean"], signed=True), "Control": "—", "Stat": f"t = {adj2['ols_hc1']['treated']['t_stat']:.4f}", "p-value": fmt_p_value(adj2["ols_hc1"]["treated"]["p_value_two_sided"]), "Assessment": "Consistent w/ ITT"},
            {"Check": "Daytime Spillover", "Treatment": f"{ex['daytime_spillover_check']['mean_treatment']:.4f}", "Control": f"{ex['daytime_spillover_check']['mean_control']:.4f}", "Stat": f"t = {ex['daytime_spillover_check']['t_stat']:.4f}", "p-value": fmt_p_value(ex["daytime_spillover_check"]["p_value_two_sided"]), "Assessment": "No detected shift (NS)"},
        ]
    )
    st.dataframe(checks_df, use_container_width=True, hide_index=True)

    render_section_header("Causal Interpretation & Limitations", "Methodology: unadjusted ITT primary + covariate-adjusted sensitivity")
    st.markdown(
        """
        <div class="brief-grid">
            <div class="brief-item">
                <div class="brief-q">Mechanism: Repeat Intensity, Not New Buyers</div>
                <div class="brief-a">Free delivery showed no statistically significant expansion of the night buyer base (+1.67%, p=0.3773)
                or basket size (+₹0.99 AOV, p=0.7081). Nearly all of the +14.85% lift came from existing night buyers
                ordering more frequently (+12.97%, p=1.37e-29).</div>
            </div>
            <div class="brief-item brief-item-gold">
                <div class="brief-q brief-q-gold">Could the Experiment Result Be Wrong?</div>
                <div class="brief-a">Two modest pre-treatment imbalances (tenure, active %) were controlled via OLS-HC1 (+14.89%–+14.93%, unchanged).
                Still, SUTVA assumes no household account sharing, non-significant W16/AOV results do not prove zero true effect, and LTV beyond Week 16 is unobserved.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# PAGE 4 — OFFICIAL VS SCENARIOS (Strict separation of baseline vs hypothetical)
# ---------------------------------------------------------------------------
elif page == "Official vs Scenarios":
    render_hero(
        title="Official Results vs Sensitivity Scenarios",
        subtitle="Strict separation between official cost_sheet.json answers and refund, timestamp-attribution, and static ₹25-fee counterfactuals.",
        pills=[("Primary Model Locked", "ledger-pill-gold"), ("Static ₹25 Fee ≠ Demand Forecast", "")],
    )
    render_glossary([("Sensitivity", "Assumption impact"), ("Official", "Literal cost_sheet.json"), ("Static fee", "Assumes unchanged volume")])
    render_filter_note(
        "All scenario tables and charts represent <strong>full-period locked benchmarks</strong>. "
        "Hypothetical and sensitivity rows are never mixed into official Q1–Q12 headline figures."
    )
    render_scope_banner(
        "Scenario Separation Notice",
        static_scen["disclaimer"] + " Refund −22% assumes underlying goods value is recovered via resale or credit; "
        "−100% represents a full-GMV stress scenario. Non-resellable grocery loss depends on actual COGS (implied 78%) and recovery.",
    )

    st_ov = static_scen["all_25_inr_fee"]["overall_night"]
    ref22_n = q6_night["refund_adjusted_sensitivity"]["margin_22pct_impact"]
    ref100_n = q6_night["refund_adjusted_sensitivity"]["full_100pct_gmv_stress_test"]

    render_kpi_strip(
        [
            {"label": "Official Baseline (Night)", "value": fmt_inr(q6_night["per_order"]["contribution_margin_inr"]), "sub": f"BE {q6_be:.2f} ord/SN · Official Q6", "tone": "default"},
            {"label": "Refund −22% (Sensitivity)", "value": fmt_inr(ref22_n["contribution_margin_per_order_inr"]), "sub": f"{ref22_n['contribution_margin_per_order_inr'] - q6_night['per_order']['contribution_margin_inr']:+.2f} vs official", "tone": "gold"},
            {"label": "Static ₹25 Fee (Hypothetical)", "value": fmt_inr(st_ov["hypothetical_cm_per_order_inr"]), "sub": f"BE {st_ov['hypothetical_breakeven_orders_per_sn']:.2f} ord/SN · NOT a forecast", "tone": "teal"},
        ]
    )

    render_section_header("Overall Night CM / Order: Official vs All Scenarios", "Same scale comparison across official, sensitivity & hypothetical models")
    with st.container(border=True):
        st.altair_chart(chart_overall_scenario_delta(q6_night, st_ov), use_container_width=True)
        render_insight(
            "Refund write-offs worsen Night CM to −₹24.36 (−22% margin) or −₹34.44 (full-GMV stress), while a hypothetical ₹25 fee narrows—but does not eliminate—the overall loss (−₹8.10/ord)."
        )

    render_section_header("City-Level Scenario Comparison", "Bengaluru & Mumbai flip positive ONLY if volume holds unchanged under ₹25 fee")
    with st.container(border=True):
        st.altair_chart(chart_scenario_comparison(q7_cities, static_scen["all_25_inr_fee"]["by_city"]), use_container_width=True)
        render_insight(
            "Under the static ₹25-fee illustration, Bengaluru (+₹11.49) and Mumbai (+₹4.26) turn contribution-positive, whereas Hyderabad (−₹39.03) and Gurugram (−₹37.04) stay deeply negative without store consolidation."
        )

    tab_ov, tab_city, tab_q9 = st.tabs(["Overall Night & Day Summary", "Static ₹25 Fee by City (Hypothetical)", "Q9 Refund Attribution (+6.0h Lag)"])
    with tab_ov:
        scen_tbl = pd.DataFrame(
            [
                {"Model / Scenario": "Official Primary (cost_sheet.json)", "Type": "Official", "Night Total CM": q6_night["total_contribution_margin_inr"], "Night CM / Ord": q6_night["per_order"]["contribution_margin_inr"], "Day CM / Ord": q6_day["per_order"]["contribution_margin_inr"], "BE Ord/SN": q6_be},
                {"Model / Scenario": "Sensitivity: Refund −22% Margin", "Type": "Sensitivity", "Night Total CM": ref22_n["total_contribution_margin_inr"], "Night CM / Ord": ref22_n["contribution_margin_per_order_inr"], "Day CM / Ord": q6_day["refund_adjusted_sensitivity"]["margin_22pct_impact"]["contribution_margin_per_order_inr"], "BE Ord/SN": None},
                {"Model / Scenario": "Stress Test: Refund −100% GMV", "Type": "Stress Test", "Night Total CM": ref100_n["total_contribution_margin_inr"], "Night CM / Ord": ref100_n["contribution_margin_per_order_inr"], "Day CM / Ord": q6_day["refund_adjusted_sensitivity"]["full_100pct_gmv_stress_test"]["contribution_margin_per_order_inr"], "BE Ord/SN": None},
                {"Model / Scenario": "Static ₹25 Fee (NOT a forecast)", "Type": "Hypothetical", "Night Total CM": st_ov["hypothetical_total_cm_inr"], "Night CM / Ord": st_ov["hypothetical_cm_per_order_inr"], "Day CM / Ord": None, "BE Ord/SN": st_ov["hypothetical_breakeven_orders_per_sn"]},
            ]
        )
        st.dataframe(
            scen_tbl,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Night Total CM": st.column_config.NumberColumn("Night Total CM (₹)", format="₹%.2f"),
                "Night CM / Ord": st.column_config.NumberColumn("Night CM / Ord (₹)", format="₹%.2f"),
                "Day CM / Ord": st.column_config.NumberColumn("Day CM / Ord (₹)", format="₹%.2f"),
                "BE Ord/SN": st.column_config.NumberColumn("BE Ord / SN", format="%.2f"),
            },
        )
    with tab_city:
        sc_city_df = pd.DataFrame(static_scen["all_25_inr_fee"]["by_city"])[
            ["city", "delivered_orders_unchanged", "actual_official_cm_per_order_inr", "hypothetical_cm_per_order_inr", "hypothetical_total_cm_inr", "hypothetical_breakeven_orders_per_sn"]
        ]
        st.dataframe(
            sc_city_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "city": "City",
                "delivered_orders_unchanged": st.column_config.NumberColumn("Orders (Unchanged)", format="%d"),
                "actual_official_cm_per_order_inr": st.column_config.NumberColumn("Official CM/Ord (₹)", format="₹%.2f"),
                "hypothetical_cm_per_order_inr": st.column_config.NumberColumn("Static ₹25 Fee CM/Ord (₹)", format="₹%.2f"),
                "hypothetical_total_cm_inr": st.column_config.NumberColumn("Static ₹25 Fee Total (₹)", format="₹%.2f"),
                "hypothetical_breakeven_orders_per_sn": st.column_config.NumberColumn("Hypothetical BE Ord/SN", format="%.2f"),
            },
        )
    with tab_q9:
        q9_evt = q9["sensitivity_event_time_refund_attribution"]
        q9_tbl = pd.DataFrame(
            [
                {"Attribution": "Parent Order Timestamp (Primary)", "Night Refund %": q9["night"]["refund_rate_pct"], "Night Refunds": q9["night"]["refund_order_count"], "Day Refund %": q9["day"]["refund_rate_pct"], "Day Refunds": q9["day"]["refund_order_count"]},
                {"Attribution": "Refund Event Timestamp (+6.0h Lag)", "Night Refund %": q9_evt["night_refund_rate_pct"], "Night Refunds": q9_evt["night_refund_count"], "Day Refund %": q9_evt["day_refund_rate_pct"], "Day Refunds": q9_evt["day_refund_count"]},
            ]
        )
        st.dataframe(
            q9_tbl,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Night Refund %": st.column_config.NumberColumn("Night Refund %", format="%.2f%%"),
                "Day Refund %": st.column_config.NumberColumn("Day Refund %", format="%.2f%%"),
            },
        )


# ---------------------------------------------------------------------------
# PAGE 5 — TRENDS, Q1–Q12 & AUDIT (M1 + M3 + M5 + M6 + M7)
# ---------------------------------------------------------------------------
elif page == "Trends, Q1–Q12 & Audit":
    render_hero(
        title="Trends, Q1–Q12, Drill-Down & Audit",
        subtitle="Interactive filtered explorer (M5), all 12 official SQL queries & answers (M3), cleaning audit incl. missing values (M1), EDA trends, compact CFO memo (M6), and AI judgment log (M7).",
        pills=[("M1–M7 Complete", "ledger-pill-teal"), (f"Slice: {filter_badge}" if has_filter else "Use sidebar filters for live drill-down", "")],
    )

    tab_exp, tab_q12, tab_m1, tab_trends, tab_memo, tab_ai = st.tabs(
        ["Explorer & Drill-Down (M5)", "Q1–Q12 & SQL (M3)", "Cleaning Audit (M1)", "Demand Trends (EDA)", "CFO Memo (M6)", "AI Judgment (M7)"]
    )

    with tab_exp:
        render_glossary([("AOV", "Average order value"), ("GMV", "Gross merchandise value"), ("CM", "Contribution margin"), ("Multi-filter", "Non-additive repeat rate")])
        render_section_header("Live Filtered Metrics (M5)", f"Active: {filter_badge}")
        render_m5_slice_strip()
        st.markdown('<div style="height:0.65rem;"></div>', unsafe_allow_html=True)
        drill = f_cube[
            ["week_num", "city", "hour_band", "experiment_group", "delivered_orders", "gross_gmv_inr", "net_gmv_inr", "refunded_gmv_inr", "net_revenue_inr", "variable_cm_inr", "on_time_orders"]
        ].copy()
        drill["aov_inr"] = drill["gross_gmv_inr"] / drill["delivered_orders"]
        drill["var_cm_per_order"] = drill["variable_cm_inr"] / drill["delivered_orders"]
        drill["on_time_pct"] = 100.0 * drill["on_time_orders"] / drill["delivered_orders"]
        st.dataframe(
            drill.sort_values(["week_num", "city", "hour_band", "experiment_group"]),
            use_container_width=True,
            hide_index=True,
            column_config={
                "week_num": st.column_config.NumberColumn("Week", format="W%d"),
                "city": "City",
                "hour_band": "Hour Band",
                "experiment_group": "Group",
                "delivered_orders": st.column_config.NumberColumn("Orders", format="%d"),
                "gross_gmv_inr": st.column_config.NumberColumn("Gross GMV (₹)", format="₹%.0f"),
                "net_gmv_inr": st.column_config.NumberColumn("Net GMV (₹)", format="₹%.0f"),
                "refunded_gmv_inr": st.column_config.NumberColumn("Refunded (₹)", format="₹%.0f"),
                "net_revenue_inr": st.column_config.NumberColumn("Net Rev (₹)", format="₹%.0f"),
                "variable_cm_inr": st.column_config.NumberColumn("Var CM (₹)", format="₹%.0f"),
                "on_time_orders": st.column_config.NumberColumn("On-Time Ord", format="%d"),
                "aov_inr": st.column_config.NumberColumn("AOV (₹)", format="₹%.2f"),
                "var_cm_per_order": st.column_config.NumberColumn("Var CM/Ord (₹)", format="₹%.2f"),
                "on_time_pct": st.column_config.NumberColumn("On-Time %", format="%.2f%%"),
            },
        )

    with tab_q12:
        st.markdown(data["official_queries"], unsafe_allow_html=True)

    with tab_m1:
        rc_a = audit["raw_counts"]
        dup_a = audit["duplicates"]
        tst_a = audit["test_orders"]
        aft_a = audit["after_cleaning_counts"]
        ref_a = audit["refund_linkage"]
        render_micro_strip(
            [
                {"label": "Raw Orders", "value": f"{rc_a['orders_rows']:,}", "sub": f"{rc_a['utc_rows_ending_with_z']:,} UTC (Z) + {rc_a['ist_app_rows']:,} IST", "tone": "default"},
                {"label": "Duplicates Removed", "value": f"−{dup_a['duplicate_order_id_rows_removed']:,}", "sub": f"{dup_a['duplicate_order_id_rows_nontest']:,} non-test + {dup_a['duplicate_order_id_rows_test']:,} test", "tone": "gold"},
                {"label": "Test Orders Excluded", "value": f"−{tst_a['unique_test_order_ids_excluded_after_dedup']:,}", "sub": "Saved separately for audit", "tone": "gold"},
                {"label": "Clean Delivered", "value": f"{aft_a['delivered_orders']:,}", "sub": f"+ {aft_a['cancelled_orders']:,} cancelled + {aft_a['refund_rows']:,} refunds", "tone": "teal"},
            ]
        )
        issues_df = pd.DataFrame(
            [
                {"Issue": "Mixed UTC/IST timestamps", "Affected Rows": f"{rc_a['utc_rows_ending_with_z']:,}", "Fix Applied": "Converted legacy_pos (Z) UTC → Asia/Kolkata; localized app as IST"},
                {"Issue": "Duplicate order_id rows", "Affected Rows": f"{dup_a['duplicate_order_id_rows_removed']:,} ({dup_a['exact_full_row_duplicates']:,} exact)", "Fix Applied": "Validated 0 substantive conflicts; deterministic dedup keeping app"},
                {"Issue": "City spelling/whitespace drift", "Affected Rows": f"{rc_a['city_mismatch_vs_store_raw']:,} ({rc_a['city_distinct_raw']} variants)", "Fix Applied": "Mapped via canonical stores.city (0 mismatches post-fix)"},
                {"Issue": "QA test orders (is_test=True)", "Affected Rows": f"{tst_a['raw_test_rows']:,} raw ({tst_a['unique_test_order_ids_excluded_after_dedup']:,} unique)", "Fix Applied": "Excluded from analysis; preserved separately for audit"},
                {"Issue": "Refund -R linkage & +6h lag", "Affected Rows": f"{ref_a['total_unique_refund_rows']:,}", "Fix Applied": "Linked 100% via -R suffix; attributed to parent order timestamp"},
                {"Issue": "Missing delivered_minutes", "Affected Rows": f"{aft_a['cancelled_orders'] + aft_a['refund_rows']:,} non-delivered", "Fix Applied": "Structurally null on 8,661 cancelled + 10,005 refunds (0 delivered nulls)"},
                {"Issue": "Missing promo_code (optional)", "Affected Rows": "259,991 delivered", "Fix Applied": "Retained as null (non-promo orders); zero impact on cost formula"},
            ]
        )
        st.dataframe(issues_df, use_container_width=True, hide_index=True)
        passed = sum(audit["validation_checks"].values())
        total_chk = len(audit["validation_checks"])
        st.caption(f"Phase 2 checks: {passed}/{total_chk} · Phase 3 EDA: 16/16 · Phase 4 Business Metrics: 17/17 · Phase 5 Unit Econ: 18/18 · Phase 5 Experiment: 12/12 · Bonus: 6/6.")

    with tab_trends:
        with st.container(border=True):
            st.altair_chart(chart_weekly_orders_16w(ed["temporal"]["weekly"]), use_container_width=True)
            render_insight(
                "Pre-launch Weeks 1–8 had zero midnight orders; Night Owl launch in Week 9 added 29,343 orders (16.89% post-launch share) without visibly depressing daytime volume."
            )
        st.markdown('<div style="height:0.55rem;"></div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.altair_chart(chart_hourly_ist(ed["temporal"]["hourly_post_launch"]), use_container_width=True)
            render_insight(
                "Demand peaks during evening/daytime IST hours and drops sharply to exactly zero orders across the 04:00–05:59 IST closed maintenance window."
            )

    with tab_memo:
        st.markdown(data["cfo_memo"])

    with tab_ai:
        st.markdown(data["ai_judgment"])


# ---------------------------------------------------------------------------
# PAGE 6 — BONUS: GROWTH INTELLIGENCE & FORECAST
# ---------------------------------------------------------------------------
else:
    b1 = bonus["bonus_1_night_to_day"]
    b2 = bonus["bonus_2_night_forecast"]
    p1 = b1["primary_all_42k_day_comparison"]
    sel_b = b1["selection_bias_diagnostics"]
    sm = b2["selected_model"]

    render_hero(
        title="Growth Intelligence & Forecast",
        subtitle="Bonus 1: Do night buyers also order more during the day? · Bonus 2: Four-week Night Owl demand forecast (Weeks 17–20) with time-based rolling-origin backtesting.",
        pills=[("Bonus 1 & 2 · Verified Aggregates", "ledger-pill-teal"), ("Zero Data Leakage · Observational Caveats", "ledger-pill-gold")],
    )
    render_glossary([("WAPE", "Weighted absolute % error"), ("MAE", "Mean absolute error"), ("PI", "Prediction interval"), ("Forecast", "Future demand estimate"), ("DiD", "Difference-in-differences")])

    render_section_header("Bonus 1 — Night-to-Day Customer Behaviour", "All 42,000 customers · Avoids active-day conditioning bias")
    render_kpi_strip(
        [
            {"label": "Day Orders / User (Night Cohort)", "value": f"{p1['day_orders_per_customer']['mean_night_cohort']:.2f}", "sub": f"n = {b1['counts']['night_buyers']:,} Night buyers", "tone": "gold"},
            {"label": "Day Orders / User (Non-Night)", "value": f"{p1['day_orders_per_customer']['mean_day_only_cohort']:.2f}", "sub": f"n = {b1['counts']['non_night_customers']:,} (incl. 4,420 inactive)", "tone": "teal"},
            {"label": "Daytime Difference", "value": fmt_pct(p1["day_orders_per_customer"]["pct_diff"], signed=True), "sub": f"p = {p1['day_orders_per_customer']['p_value_two_sided']:.4f} (NS)", "tone": "default"},
            {"label": "Total Orders / User (Day+Night)", "value": f"{p1['total_orders_per_customer_day_plus_night']['mean_night_cohort']:.2f} vs {p1['total_orders_per_customer_day_plus_night']['mean_day_only_cohort']:.2f}", "sub": f"{p1['total_orders_per_customer_day_plus_night']['pct_diff']:+.2f}% (+3.27 night orders)", "tone": "teal"},
        ]
    )
    with st.container(border=True):
        st.altair_chart(chart_bonus_night_to_day(b1), use_container_width=True)
        render_insight(
            "Night buyers place virtually the same number of daytime orders as non-night customers (3.44 vs 3.44, +0.05%, p = 0.9602), while their ~3.27 night orders stack on top as incremental total volume."
        )

    b1_tbl = pd.DataFrame(
        [
            {"Metric (W9–W16)": "Day Orders / Customer (all 42k)", "Night Cohort": f"{p1['day_orders_per_customer']['mean_night_cohort']:.4f}", "Non-Night": f"{p1['day_orders_per_customer']['mean_day_only_cohort']:.4f}", "Diff": f"{p1['day_orders_per_customer']['abs_diff']:+.4f} ({p1['day_orders_per_customer']['pct_diff']:+.2f}%)", "p-value": f"{p1['day_orders_per_customer']['p_value_two_sided']:.4f}"},
            {"Metric (W9–W16)": "Day GMV / Customer (all 42k)", "Night Cohort": fmt_inr(p1["day_gmv_per_customer"]["mean_night_cohort"]), "Non-Night": fmt_inr(p1["day_gmv_per_customer"]["mean_day_only_cohort"]), "Diff": f"{fmt_inr(p1['day_gmv_per_customer']['abs_diff'], signed=True)} ({p1['day_gmv_per_customer']['pct_diff']:+.2f}%)", "p-value": f"{p1['day_gmv_per_customer']['p_value_two_sided']:.4f}"},
            {"Metric (W9–W16)": "Day AOV (Clustered SE)", "Night Cohort": fmt_inr(p1["day_aov_cluster_robust"]["mean_night_cohort"]), "Non-Night": fmt_inr(p1["day_aov_cluster_robust"]["mean_day_only_cohort"]), "Diff": f"{fmt_inr(p1['day_aov_cluster_robust']['abs_diff'], signed=True)} ({p1['day_aov_cluster_robust']['pct_diff']:+.2f}%)", "p-value": f"{p1['day_aov_cluster_robust']['p_value_two_sided']:.4f}"},
            {"Metric (W9–W16)": "Day Repeat % (≥1 Day buyer)", "Night Cohort": fmt_pct(100 * p1["day_repeat_rate_among_day_buyers"]["mean_night_cohort"]), "Non-Night": fmt_pct(100 * p1["day_repeat_rate_among_day_buyers"]["mean_day_only_cohort"]), "Diff": f"{100 * p1['day_repeat_rate_among_day_buyers']['abs_diff']:+.2f} pp", "p-value": f"{p1['day_repeat_rate_among_day_buyers']['p_value_two_sided']:.4f}"},
            {"Metric (W9–W16)": "Sensitivity: Active Day Buyers Only", "Night Cohort": f"{b1['sensitivity_active_day_buyers_only']['day_orders_per_active_day_buyer']['mean_night_cohort']:.4f}", "Non-Night": f"{b1['sensitivity_active_day_buyers_only']['day_orders_per_active_day_buyer']['mean_day_only_cohort']:.4f}", "Diff": f"{b1['sensitivity_active_day_buyers_only']['day_orders_per_active_day_buyer']['pct_diff']:+.2f}%", "p-value": f"{b1['sensitivity_active_day_buyers_only']['day_orders_per_active_day_buyer']['p_value_two_sided']:.4f}"},
            {"Metric (W9–W16)": "Selection Check: Pre-Launch Day Ord (W1–W8)", "Night Cohort": f"{sel_b['pre_launch_day_orders_per_customer']['mean_night_cohort']:.4f}", "Non-Night": f"{sel_b['pre_launch_day_orders_per_customer']['mean_day_only_cohort']:.4f}", "Diff": f"{sel_b['pre_launch_day_orders_per_customer']['pct_diff']:+.2f}%", "p-value": f"{sel_b['pre_launch_day_orders_per_customer']['p_value_two_sided']:.4f}"},
            {"Metric (W9–W16)": "Post−Pre DiD Day Orders", "Night Cohort": "—", "Non-Night": "—", "Diff": f"{sel_b['diff_in_diff_post_minus_pre_day_orders']['abs_diff']:+.4f}", "p-value": f"{sel_b['diff_in_diff_post_minus_pre_day_orders']['p_value_two_sided']:.4f}"},
            {"Metric (W9–W16)": "OLS-HC1 Adj. (pre_orders + tenure)", "Night Cohort": "—", "Non-Night": "—", "Diff": f"{sel_b['ols_hc1_adjusted_diff']['coef_night_buyer_orders']:+.4f}", "p-value": f"{sel_b['ols_hc1_adjusted_diff']['p_value_two_sided']:.4f}"},
        ]
    )
    st.dataframe(b1_tbl, use_container_width=True, hide_index=True)
    render_scope_banner(
        "Selection Bias & Causal Limit",
        b1["cohort_definitions"]["why_not_day_only_as_primary"] + " This is an observational comparison — do not claim night ordering causes higher daytime demand.",
    )

    render_section_header("Bonus 2 — Four-Week Night Demand Forecast (Weeks 17–20)", "23 Nov – 20 Dec 2026 IST · Expanding-window rolling-origin CV")
    with st.container(border=True):
        st.altair_chart(chart_bonus_forecast(b2), use_container_width=True)
        render_insight(
            f"At unchanged policy mix, Night demand is forecast at {b2['four_week_total_forecast']:,.0f} orders across Weeks 17–20 "
            f"(3,553/week, or 31.72 orders/store-night) — still 15.5 orders/store-night below the 47.22 break-even."
        )
    st.markdown('<div style="height:0.55rem;"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.altair_chart(chart_bonus_backtest(b2), use_container_width=True)
        render_insight(
            f"{sm['model_label']} achieved the lowest 4-fold WAPE ({sm['cv_wape_pct']:.2f}%, MAE {sm['cv_mae_orders_per_day']:.2f}/day) because W12–W16 stabilized after early launch novelty faded."
        )

    fc_df = pd.DataFrame(b2["weekly_forecast"])[
        ["week_num", "start_date_ist", "end_date_ist", "forecast_orders", "pi80_low", "pi80_high", "pi95_low", "pi95_high", "orders_per_store_night"]
    ]
    st.dataframe(
        fc_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "week_num": st.column_config.NumberColumn("Week", format="W%d"),
            "start_date_ist": "Start (IST)",
            "end_date_ist": "End (IST)",
            "forecast_orders": st.column_config.NumberColumn("Forecast", format="%.1f"),
            "pi80_low": st.column_config.NumberColumn("80% PI Low", format="%.1f"),
            "pi80_high": st.column_config.NumberColumn("80% PI High", format="%.1f"),
            "pi95_low": st.column_config.NumberColumn("95% PI Low", format="%.1f"),
            "pi95_high": st.column_config.NumberColumn("95% PI High", format="%.1f"),
            "orders_per_store_night": st.column_config.NumberColumn("Ord / Store-Night", format="%.2f"),
        },
    )
    st.caption("Limitations: Only 8 post-launch weeks exist (no holiday/weather covariates). Assumes 50/50 free-delivery policy continuity; restoring the ₹25 fee may reduce actual demand below baseline.")


# ---------------------------------------------------------------------------
# Global Footer, Caveat & Shared Floating Ask Ledger Widget (Every Page)
# ---------------------------------------------------------------------------
render_scope_banner(
    "Analytical Scope & Caveats",
    "All margins represent contribution margin under the official cost_sheet.json formula — not company-level net "
    "profit or loss. Static ₹25-fee scenarios assume unchanged observed volume and are not demand forecasts. "
    "Long-term LTV beyond Week 16 is outside the observation window.",
)
render_footer(
    left_text="The 00:00 IST Ledger · M1–M7 + Bonus 1–3",
    right_text="Deployment-safe aggregates only · Zero raw or order-level data published",
)
render_ask_ledger_widget(data)
