"""Phase 6 — Refined Executive Overview (Visual Review Checkpoint).

Project: The 00:00 IST Ledger — Unit Economics & Experiment Readout for Zippto Night Owl
Reads strictly from verified Phase 3–5 JSON outputs under reports/.
Run locally with: streamlit run app/dashboard.py
"""

from __future__ import annotations

import html

import streamlit as st

from charts import (
    chart_city_night_cm,
    chart_lift_vs_margin,
    chart_night_margin_bridge,
    chart_weekly_novelty,
)
from components import (
    fmt_inr,
    fmt_inr_compact,
    fmt_p_value,
    fmt_pct,
    night_owl_emblem_svg,
    render_hero,
    render_kpi_strip,
    render_micro_strip,
    render_scope_banner,
    render_section_header,
)
from data_loader import load_verified_reports
from theme import get_custom_css, register_altair_theme

st.set_page_config(
    page_title="The 00:00 IST Ledger · Executive Overview",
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

avg_orders_sn = q6_night["delivered_orders"] / sn_cal["total_eligible_store_nights"]
be_gap = avg_orders_sn - q6_be
worst_row = q7_cities[0]
best_row = q7_cities[-1]
w9_lift = float(weekly_nov[0]["pct_lift"])
w16_lift = float(weekly_nov[-1]["pct_lift"])
w16_p = float(weekly_nov[-1]["p_value_two_sided"])

# ---------------------------------------------------------------------------
# Sidebar — Minimal Brand, Page Plan, City Filter & Locked Model Scope
# ---------------------------------------------------------------------------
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

    st.markdown('<div class="nav-caption">Pages</div>', unsafe_allow_html=True)
    for name, active, badge in [
        ("Executive Overview", True, "Active"),
        ("Unit Economics & Cities", False, "Planned"),
        ("Experiment & Novelty", False, "Planned"),
        ("Official vs Scenarios", False, "Planned"),
        ("Trends, Q1–Q12 & Audit", False, "Planned"),
    ]:
        item_cls = "nav-item nav-item-active" if active else "nav-item"
        badge_cls = "nav-badge nav-badge-active" if active else "nav-badge"
        st.markdown(
            f'<div class="{item_cls}"><span>{html.escape(name)}</span>'
            f'<span class="{badge_cls}">{html.escape(badge)}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        "<hr style='border:0;border-top:1px solid rgba(131,220,224,0.14);margin:0.85rem 0;'>",
        unsafe_allow_html=True,
    )

    city_options = ["All Cities"] + [c["city"] for c in q7_cities]
    selected_city = st.selectbox(
        "Highlight City",
        options=city_options,
        index=0,
        help="Highlights the selected city in Q7 chart and table. Primary KPIs remain pinned to all-city official totals.",
    )

    st.markdown(
        "<hr style='border:0;border-top:1px solid rgba(131,220,224,0.14);margin:0.85rem 0;'>",
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="sidebar-meta">
            <div style="color:#E8BC83;font-weight:600;font-size:0.70rem;letter-spacing:0.06em;text-transform:uppercase;margin-bottom:0.25rem;">
                Primary Model · Locked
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

# ---------------------------------------------------------------------------
# Hero Header (Minimal Skyline + Geometric 00:00 Emblem)
# ---------------------------------------------------------------------------
render_hero(
    title="The 00:00 IST Ledger",
    subtitle=(
        "Financial intelligence and experiment readout for Zippto Night Owl (00:00–03:59 IST). "
        "Assesses whether midnight grocery delivery covers its operating costs and whether free "
        "delivery creates durable, margin-positive demand."
    ),
    pills=[
        ("Post-Launch · 28 Sep – 22 Nov 2026 IST (56 Days)", "ledger-pill-teal"),
        ("Primary View · Official cost_sheet.json", "ledger-pill-gold"),
        ("Q1–Q12 Verified", ""),
    ],
)

# ---------------------------------------------------------------------------
# 4 Primary KPIs ONLY (responsive CSS grid: 4-up -> 2x2 -> 1-col)
# ---------------------------------------------------------------------------
render_kpi_strip(
    [
        {
            "label": "Night CM / Order (Q6)",
            "value": fmt_inr(q6_night["per_order"]["contribution_margin_inr"]),
            "sub": f"Total {fmt_inr_compact(q6_night['total_contribution_margin_inr'])} · {q6_night['delivered_orders']:,} orders",
            "tone": "negative",
        },
        {
            "label": "Day CM / Order (Q6)",
            "value": fmt_inr(q6_day["per_order"]["contribution_margin_inr"], signed=True),
            "sub": f"Total {fmt_inr_compact(q6_day['total_contribution_margin_inr'])} · {q6_day['delivered_orders']:,} orders",
            "tone": "teal",
        },
        {
            "label": "Orders / Store-Night",
            "value": f"{avg_orders_sn:.2f}",
            "sub": f"{be_gap:+.2f} vs BE · {sn_cal['total_eligible_store_nights']} nights",
            "tone": "default",
        },
        {
            "label": "Break-Even / Store-Night",
            "value": f"{q6_be:.2f}",
            "sub": f"Current mix · {fmt_inr(sn_cal['cost_per_store_night_inr'], 0)}/night",
            "tone": "gold",
        },
    ]
)

# ---------------------------------------------------------------------------
# Dominant Visualization: Night Margin Bridge (Full Content Width)
# ---------------------------------------------------------------------------
render_section_header(
    "Night Economics: Per-Order Margin Bridge",
    "Official contribution margin (excludes corporate overhead, daytime rent, and marketing)",
)

with st.container(border=True):
    st.altair_chart(chart_night_margin_bridge(q6_night["per_order"]), use_container_width=True)
    st.markdown(
        f'<div class="panel-note">'
        f'Each delivered night order generates <strong style="color:#E8BC83;">{fmt_inr(q6_night["per_order"]["variable_cm_before_fixed_inr"])}</strong> '
        f'in variable contribution margin before fixed costs — short of the '
        f'<strong style="color:#F0786A;">{fmt_inr(q6_night["per_order"]["fixed_night_store_cost_inr"])}/order</strong> '
        f'fixed night-store burden ({fmt_inr(sn_cal["cost_per_store_night_inr"], 0)} × {sn_cal["total_eligible_store_nights"]} store-nights ÷ {q6_night["delivered_orders"]:,} orders).'
        f'</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Section 2: City Performance (Q7) — Stacked cleanly for zero laptop squeezing
# ---------------------------------------------------------------------------
render_section_header(
    "City Performance & Break-Even Gap",
    "Secondary KPIs & Q7 ranking · 224 eligible store-nights per city",
)

render_micro_strip(
    [
        {
            "label": "Worst City (Q7)",
            "value": f"{worst_row['city']} ({fmt_inr(worst_row['cm_per_order_inr'])})",
            "sub": f"{worst_row['avg_orders_per_store_night']:.2f} orders/store-night",
            "tone": "negative",
        },
        {
            "label": "Closest to Break-Even",
            "value": f"{best_row['city']} ({fmt_inr(best_row['cm_per_order_inr'])})",
            "sub": f"{best_row['avg_orders_per_store_night']:.2f} orders/store-night",
            "tone": "gold",
        },
        {
            "label": "Net GMV Since Launch (Q2)",
            "value": fmt_inr_compact(bm["questions"]["Q2"]["overall"]["net_gmv_inr"]),
            "sub": f"{bm['questions']['Q2']['overall']['delivered_orders']:,} delivered orders · Day + Night",
            "tone": "teal",
        },
    ]
)

with st.container(border=True):
    st.altair_chart(chart_city_night_cm(q7_cities, selected_city), use_container_width=True)

rows_html = []
for row in q7_cities:
    is_sel = selected_city != "All Cities" and row["city"] == selected_city
    tr_cls = ' class="row-highlight"' if is_sel else ""
    rows_html.append(
        f"<tr{tr_cls}>"
        f"<td>{row['rank_worst_to_best']}</td>"
        f"<td><strong>{html.escape(row['city'])}</strong></td>"
        f"<td class='num'>{row['delivered_orders']:,}</td>"
        f"<td class='num'>{row['avg_orders_per_store_night']:.2f}</td>"
        f"<td class='num'>{fmt_inr(row['per_order']['net_revenue_inr'])}</td>"
        f"<td class='num'>{fmt_inr(row['per_order']['variable_cm_before_fixed_inr'])}</td>"
        f"<td class='num'>{fmt_inr(row['per_order']['fixed_night_store_cost_inr'])}</td>"
        f"<td class='num neg-text'>{fmt_inr(row['total_contribution_margin_inr'])}</td>"
        f"<td class='num neg-text'>{fmt_inr(row['cm_per_order_inr'])}</td>"
        "</tr>"
    )
rows_html.append(
    f"<tr class='row-total'>"
    f"<td>—</td><td>All Cities (Q6)</td>"
    f"<td class='num'>{q6_night['delivered_orders']:,}</td>"
    f"<td class='num'>{avg_orders_sn:.2f}</td>"
    f"<td class='num'>{fmt_inr(q6_night['per_order']['net_revenue_inr'])}</td>"
    f"<td class='num'>{fmt_inr(q6_night['per_order']['variable_cm_before_fixed_inr'])}</td>"
    f"<td class='num'>{fmt_inr(q6_night['per_order']['fixed_night_store_cost_inr'])}</td>"
    f"<td class='num neg-text'>{fmt_inr(q6_night['total_contribution_margin_inr'])}</td>"
    f"<td class='num neg-text'>{fmt_inr(q6_night['per_order']['contribution_margin_inr'])}</td>"
    "</tr>"
)

st.markdown(
    f"""
    <div style="height:0.65rem;"></div>
    <div class="ledger-table-wrap">
        <table class="ledger-table">
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>City</th>
                    <th class="num">Orders</th>
                    <th class="num">Ord / Night</th>
                    <th class="num">Net Rev</th>
                    <th class="num">Var CM</th>
                    <th class="num">Fixed</th>
                    <th class="num">Total CM</th>
                    <th class="num">CM / Ord</th>
                </tr>
            </thead>
            <tbody>{"".join(rows_html)}</tbody>
        </table>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Section 3: Experiment Trade-Off (Q12) — Secondary KPIs + Full-Width Readouts
# ---------------------------------------------------------------------------
render_section_header(
    "Experiment Trade-Off: Free Delivery vs Control (Q12)",
    "Intention-to-Treat · All 42,000 assigned customers (incl. zero-order users)",
)

render_micro_strip(
    [
        {
            "label": "Order Lift · 8-Week ITT",
            "value": fmt_pct(q12["pct_lift"], signed=True),
            "sub": f"95% CI [{q12['pct_lift_delta_ci95_low']:+.2f}%, {q12['pct_lift_delta_ci95_high']:+.2f}%] · p = {fmt_p_value(q12['p_value_two_sided'])}",
            "tone": "teal",
        },
        {
            "label": "Week 16 Lift Residual",
            "value": fmt_pct(w16_lift, signed=True),
            "sub": f"Down from {w9_lift:+.2f}% in W9 · p = {fmt_p_value(w16_p)} (NS)",
            "tone": "gold",
        },
        {
            "label": "Night Variable CM / User",
            "value": f"{fmt_inr(var_cm_user['abs_diff'], signed=True)} ({fmt_pct(var_cm_user['pct_lift'])})",
            "sub": f"{fmt_inr(var_cm_user['mean_treatment'])} vs {fmt_inr(var_cm_user['mean_control'])} · Excl. fixed cost",
            "tone": "negative",
        },
    ]
)

with st.container(border=True):
    st.altair_chart(chart_weekly_novelty(weekly_nov), use_container_width=True)
    st.markdown(
        f'<div class="panel-note">'
        f'Early half (W9–W12): <strong style="color:#83DCE0;">{fmt_pct(early_nov["pct_lift"], signed=True)}</strong> '
        f'→ Late half (W13–W16): <strong style="color:#E8BC83;">{fmt_pct(late_nov["pct_lift"], signed=True)}</strong> '
        f'→ Week 16: <strong style="color:#F0786A;">{fmt_pct(w16_lift, signed=True)}</strong> (no statistically significant lift remaining).'
        f'</div>',
        unsafe_allow_html=True,
    )

st.markdown('<div style="height:0.65rem;"></div>', unsafe_allow_html=True)

with st.container(border=True):
    st.altair_chart(chart_lift_vs_margin(econ_imp, q12), use_container_width=True)
    st.markdown(
        f'<div class="panel-note">'
        f'Higher order volume does <strong>not</strong> equal profit: free delivery lifted 8-week night GMV/user '
        f'by <strong style="color:#83DCE0;">{fmt_pct(econ_imp["night_gmv_per_user"]["pct_lift"], signed=True)}</strong>, '
        f'yet cut 8-week night variable CM/user by '
        f'<strong style="color:#F0786A;">{fmt_inr(var_cm_user["abs_diff"], signed=True)} ({fmt_pct(var_cm_user["pct_lift"])})</strong> '
        f'under the official cost sheet.'
        f'</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Compact Executive Decision Brief (4 Required Lenses)
# ---------------------------------------------------------------------------
render_section_header(
    "Executive Decision Brief",
    "Synthesized strictly from verified Phase 4–5 metrics",
)

st.markdown(
    f"""
    <div class="brief-grid">
        <div class="brief-item brief-item-negative">
            <div class="brief-q brief-q-neg">Night Economics</div>
            <div class="brief-a">Night Owl loses <strong>{fmt_inr(q6_night["per_order"]["contribution_margin_inr"])}/order</strong>
            ({fmt_inr(q6_night["total_contribution_margin_inr"])} total). Variable margin
            (+{fmt_inr(q6_night["per_order"]["variable_cm_before_fixed_inr"])}/ord) is positive, so fixed
            night-store cost ({fmt_inr(q6_night["per_order"]["fixed_night_store_cost_inr"])}/ord) drives the deficit.</div>
        </div>
        <div class="brief-item brief-item-gold">
            <div class="brief-q brief-q-gold">City Prioritization</div>
            <div class="brief-a">Per-order variable CM is nearly flat across cities; density decides profitability.
            <strong>{best_row["city"]} ({fmt_inr(best_row["cm_per_order_inr"])})</strong> and
            <strong>{q7_cities[2]["city"]} ({fmt_inr(q7_cities[2]["cm_per_order_inr"])})</strong> sit near break-even,
            while <strong>{worst_row["city"]} ({fmt_inr(worst_row["cm_per_order_inr"])})</strong> and
            <strong>{q7_cities[1]["city"]} ({fmt_inr(q7_cities[1]["cm_per_order_inr"])})</strong> trail sharply.</div>
        </div>
        <div class="brief-item brief-item-negative">
            <div class="brief-q brief-q-neg">Experiment Trade-Off</div>
            <div class="brief-a">Free delivery delivered a temporary <strong>{fmt_pct(q12["pct_lift"], signed=True)}</strong>
            order lift (fading to <strong>{fmt_pct(w16_lift, signed=True)}</strong> by W16) while eroding
            8-week night variable CM by <strong>{fmt_inr(var_cm_user["abs_diff"])}/assigned user</strong>.</div>
        </div>
        <div class="brief-item">
            <div class="brief-q">Recommended Business Action</div>
            <div class="brief-a">End universal free delivery at night and keep the <strong>₹25 fee</strong>.
            Concentrate Night Owl density in <strong>Bengaluru &amp; Mumbai</strong>, and review store count or
            shift hours in <strong>Hyderabad &amp; Gurugram</strong> until orders approach break-even.</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Scope Banner & Footer
# ---------------------------------------------------------------------------
render_scope_banner(
    "Analytical Scope & Caveats",
    "All margins represent contribution margin under the official cost_sheet.json formula — not company-level net "
    "profit or net loss (corporate overhead, daytime rent, and marketing are excluded). Refund-adjusted sensitivities "
    "and static-volume ₹25 delivery-fee illustrations (not demand forecasts) are reserved separately for the upcoming "
    "Official vs Scenarios page. Long-term LTV beyond Week 16 is outside the experiment's observation window.",
)

st.markdown(
    """
    <div class="ledger-footer">
        <span>The 00:00 IST Ledger · Executive Overview (Page 1 of 5)</span>
        <span>Verified JSON sources · Phase 2 (17/17) · Phase 3 (16/16) · Phase 4 (17/17) · Phase 5 UE (18/18) &amp; Exp (12/12)</span>
    </div>
    """,
    unsafe_allow_html=True,
)
