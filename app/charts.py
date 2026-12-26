"""Responsive Altair chart builders styled with the midnight-ocean palette.

Information architecture rule:
- Every chart below belongs to exactly ONE dashboard page — zero duplicate charts.
- Zero fixed pixel bar widths; dynamic axis domains; crisp horizontal labels;
  reads verified Phase 4/5 & aggregate JSON/CSV data verbatim.
"""

from __future__ import annotations

from typing import Any

import altair as alt
import pandas as pd

from theme import PALETTE


def _fmt_signed_inr(val: float, decimals: int = 2) -> str:
    sign = "−" if val < 0 else ("+" if val > 0 else "")
    return f"{sign}₹{abs(val):.{decimals}f}"


def _fmt_inr(val: float, decimals: int = 2) -> str:
    sign = "−" if val < 0 else ""
    return f"{sign}₹{abs(val):.{decimals}f}"


# ---------------------------------------------------------------------------
# PAGE 1 — EXECUTIVE OVERVIEW (ONE compact summary chart, unique to Page 1)
# ---------------------------------------------------------------------------
def chart_exec_night_day_snapshot(
    night_per_order: dict[str, Any],
    day_per_order: dict[str, Any],
) -> alt.Chart:
    """Compact side-by-side summary comparing Night vs Day per-order economics."""
    rows = []
    for band, d in (("Night (00–03 IST)", night_per_order), ("Day (06–23 IST)", day_per_order)):
        items = [
            ("Net Revenue", float(d["net_revenue_inr"])),
            ("Variable Costs", float(d["rider_cost_inr"]) + float(d["packaging_cost_inr"])),
            ("Fixed Store Cost", float(d["fixed_night_store_cost_inr"])),
            ("Contribution Margin", float(d["contribution_margin_inr"])),
        ]
        for metric, val in items:
            rows.append(
                {
                    "metric": metric,
                    "band": band,
                    "value": val,
                    "label_txt": _fmt_inr(val),
                }
            )
    df = pd.DataFrame(rows)
    metric_order = ["Net Revenue", "Variable Costs", "Fixed Store Cost", "Contribution Margin"]
    band_order = ["Night (00–03 IST)", "Day (06–23 IST)"]

    lo = min(-32.0, float(df["value"].min()) - 18.0)
    hi = max(155.0, float(df["value"].max()) + 24.0)

    zero_rule = (
        alt.Chart(pd.DataFrame({"x": [0]}))
        .mark_rule(color=PALETTE["zero_line"], strokeWidth=1.1)
        .encode(x="x:Q")
    )
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=3)
        .encode(
            y=alt.Y(
                "metric:N",
                sort=metric_order,
                title=None,
                scale=alt.Scale(domain=metric_order, paddingInner=0.30, paddingOuter=0.18),
                axis=alt.Axis(labelFontSize=11.5, labelLimit=160),
            ),
            yOffset=alt.YOffset("band:N", sort=band_order),
            x=alt.X(
                "value:Q",
                title="INR per Delivered Order (Official cost_sheet.json)",
                scale=alt.Scale(domain=[lo, hi]),
                axis=alt.Axis(tickCount=6),
            ),
            color=alt.Color(
                "band:N",
                sort=band_order,
                scale=alt.Scale(
                    domain=band_order,
                    range=[PALETTE["highlight_gold"], PALETTE["accent_primary"]],
                ),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("metric:N", title="Line Item"),
                alt.Tooltip("band:N", title="Window"),
                alt.Tooltip("value:Q", title="INR / Order", format=",.2f"),
            ],
        )
    )
    lbl_pos = (
        alt.Chart(df.loc[df["value"] >= 0])
        .mark_text(align="left", dx=5, fontSize=10.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(
            y=alt.Y("metric:N", sort=metric_order),
            yOffset=alt.YOffset("band:N", sort=band_order),
            x="value:Q",
            text="label_txt:N",
        )
    )
    lbl_neg = (
        alt.Chart(df.loc[df["value"] < 0])
        .mark_text(align="right", dx=-5, fontSize=10.5, fontWeight=600, color=PALETTE["negative"])
        .encode(
            y=alt.Y("metric:N", sort=metric_order),
            yOffset=alt.YOffset("band:N", sort=band_order),
            x="value:Q",
            text="label_txt:N",
        )
    )
    return (zero_rule + bars + lbl_pos + lbl_neg).properties(
        height=245,
        title=alt.TitleParams(
            "Night vs Day Per-Order Economics Snapshot",
            subtitle="Post-launch (28 Sep – 22 Nov 2026 IST) · Full waterfall & city breakdown on Page 2",
        ),
    )


# ---------------------------------------------------------------------------
# PAGE 2 — UNIT ECONOMICS & CITIES (unique P&L forensics charts)
# ---------------------------------------------------------------------------
def chart_night_margin_bridge(night_per_order: dict[str, Any]) -> alt.Chart:
    """Full-width Night per-order revenue-to-contribution-margin waterfall (official Q6)."""
    gm = float(night_per_order["goods_margin_22pct_inr"])
    fee = float(night_per_order["delivery_fee_revenue_inr"])
    rider = -float(night_per_order["rider_cost_inr"])
    pkg = -float(night_per_order["packaging_cost_inr"])
    var_cm = float(night_per_order["variable_cm_before_fixed_inr"])
    fixed = -float(night_per_order["fixed_night_store_cost_inr"])
    final_cm = float(night_per_order["contribution_margin_inr"])

    steps = [
        ("Goods Margin", 0.0, gm, gm, "Revenue"),
        ("Delivery Fee", gm, gm + fee, fee, "Revenue"),
        ("Rider Cost", gm + fee, gm + fee + rider, rider, "Cost"),
        ("Packaging", gm + fee + rider, var_cm, pkg, "Cost"),
        ("Variable CM", 0.0, var_cm, var_cm, "Subtotal"),
        ("Fixed Store", var_cm, final_cm, fixed, "Cost"),
        ("Night CM", 0.0, final_cm, final_cm, "Final"),
    ]
    rows = []
    for label, start, end, val, kind in steps:
        hi = max(start, end)
        lo = min(start, end)
        txt = _fmt_inr(val) if kind in ("Subtotal", "Final") else _fmt_signed_inr(val)
        rows.append(
            {
                "step": label,
                "y0": start,
                "y1": end,
                "value": val,
                "label_txt": txt,
                "label_y": hi + 6.0 if val >= 0 else lo - 7.5,
                "kind": kind,
            }
        )
    df = pd.DataFrame(rows)
    step_order = [s[0] for s in steps]
    connectors = pd.DataFrame(
        [{"x": steps[i][0], "x2": steps[i + 1][0], "y": steps[i][2]} for i in range(len(steps) - 1)]
    )

    color_scale = alt.Scale(
        domain=["Revenue", "Cost", "Subtotal", "Final"],
        range=[PALETTE["accent_primary"], PALETTE["negative"], PALETTE["highlight_gold"], PALETTE["negative"]],
    )
    zero_rule = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=PALETTE["zero_line"], strokeWidth=1.1).encode(y="y:Q")
    conn_rules = (
        alt.Chart(connectors)
        .mark_rule(color="rgba(145, 171, 181, 0.34)", strokeDash=[2, 2], strokeWidth=1.0)
        .encode(x=alt.X("x:N", sort=step_order, scale=alt.Scale(domain=step_order)), x2="x2:N", y="y:Q")
    )
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=3)
        .encode(
            x=alt.X(
                "step:N",
                sort=step_order,
                title=None,
                scale=alt.Scale(domain=step_order, paddingInner=0.34, paddingOuter=0.18),
                axis=alt.Axis(labelAngle=0, labelFontSize=11, labelLimit=130),
            ),
            y=alt.Y(
                "y0:Q",
                title="INR per Delivered Night Order",
                scale=alt.Scale(domain=[min(-38.0, final_cm - 16.0), gm + fee + 20.0]),
                axis=alt.Axis(tickCount=6),
            ),
            y2="y1:Q",
            color=alt.Color("kind:N", scale=color_scale, legend=alt.Legend(title=None)),
            tooltip=[
                alt.Tooltip("step:N", title="Component"),
                alt.Tooltip("kind:N", title="Category"),
                alt.Tooltip("value:Q", title="INR / Order", format="+.2f"),
            ],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(x=alt.X("step:N", sort=step_order, scale=alt.Scale(domain=step_order)), y="label_y:Q", text="label_txt:N")
    )
    return (bars + conn_rules + zero_rule + labels).properties(
        height=305,
        title=alt.TitleParams(
            "Night Per-Order Revenue-to-Margin Waterfall (Q6)",
            subtitle="Official cost_sheet.json · 29,343 delivered night orders (00:00–03:59 IST)",
        ),
    )


def chart_m2_heatmap(m2_df: pd.DataFrame) -> alt.Chart:
    """City × Hour-Band contribution margin heatmap (M2) with INR cell labels."""
    band_order = ["Night (00–03 IST)", "Day Shoulder (22–23 IST)", "Day Core (06–21 IST)"]
    city_order = sorted(m2_df["city"].unique().tolist())
    df = m2_df.copy()
    df["label_txt"] = df["cm_per_order_inr"].map(lambda v: _fmt_signed_inr(float(v), 2))
    df["text_color"] = df["cm_per_order_inr"].map(lambda v: PALETTE["bg_main"] if v > 50 else PALETTE["text_primary"])

    color_scale = alt.Scale(
        domain=[-60, 0, 105],
        range=[PALETTE["negative"], "#233C46", PALETTE["accent_primary"]],
    )
    rects = (
        alt.Chart(df)
        .mark_rect(cornerRadius=4, stroke=PALETTE["bg_main"], strokeWidth=2)
        .encode(
            x=alt.X("hour_band:N", sort=band_order, title=None, axis=alt.Axis(labelAngle=0, labelLimit=170, labelFontSize=10.5)),
            y=alt.Y("city:N", sort=city_order, title=None, axis=alt.Axis(labelFontSize=11.5)),
            color=alt.Color("cm_per_order_inr:Q", scale=color_scale, title="CM / Ord (₹)"),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("hour_band:N", title="Hour Band"),
                alt.Tooltip("delivered_orders:Q", title="Orders", format=","),
                alt.Tooltip("net_revenue_inr:Q", title="Net Revenue (₹)", format=",.2f"),
                alt.Tooltip("fixed_night_store_cost_inr:Q", title="Fixed Cost (₹)", format=",.2f"),
                alt.Tooltip("cm_per_order_inr:Q", title="CM / Order (₹)", format="+.2f"),
            ],
        )
    )
    labels_dark = (
        alt.Chart(df.loc[df["cm_per_order_inr"] > 50])
        .mark_text(fontSize=12.5, fontWeight=700, color=PALETTE["bg_main"])
        .encode(
            x=alt.X("hour_band:N", sort=band_order),
            y=alt.Y("city:N", sort=city_order),
            text="label_txt:N",
        )
    )
    labels_light = (
        alt.Chart(df.loc[df["cm_per_order_inr"] <= 50])
        .mark_text(fontSize=12.5, fontWeight=700, color=PALETTE["text_primary"])
        .encode(
            x=alt.X("hour_band:N", sort=band_order),
            y=alt.Y("city:N", sort=city_order),
            text="label_txt:N",
        )
    )
    return (rects + labels_dark + labels_light).properties(
        height=245,
        title=alt.TitleParams(
            "City × Hour-Band Margin Heatmap (M2)",
            subtitle="CM / order (₹) · Fixed night store cost applies only to Night (00–03 IST)",
        ),
    )


def chart_city_cost_stack(cities_ranked: list[dict[str, Any]]) -> alt.Chart:
    """Stacked fixed vs variable cost per night order vs Net Revenue marker by city."""
    order = [c["city"] for c in cities_ranked]
    cost_rows = []
    rev_rows = []
    for c in cities_ranked:
        po = c["per_order"]
        city = c["city"]
        cost_rows.append({"city": city, "component": "Rider Cost", "inr": float(po["rider_cost_inr"])})
        cost_rows.append({"city": city, "component": "Packaging", "inr": float(po["packaging_cost_inr"])})
        cost_rows.append({"city": city, "component": "Fixed Night Store", "inr": float(po["fixed_night_store_cost_inr"])})
        rev_rows.append({"city": city, "net_rev": float(po["net_revenue_inr"]), "cm": float(c["cm_per_order_inr"])})

    df_cost = pd.DataFrame(cost_rows)
    df_rev = pd.DataFrame(rev_rows)
    comp_order = ["Rider Cost", "Packaging", "Fixed Night Store"]
    y_max = max(float(df_cost.groupby("city")["inr"].sum().max()), float(df_rev["net_rev"].max())) + 18.0

    bars = (
        alt.Chart(df_cost)
        .mark_bar(cornerRadius=2)
        .encode(
            x=alt.X("city:N", sort=order, scale=alt.Scale(domain=order, paddingInner=0.38), title=None, axis=alt.Axis(labelAngle=0, labelFontSize=11.5)),
            y=alt.Y("inr:Q", title="INR per Delivered Night Order", scale=alt.Scale(domain=[0, y_max])),
            order=alt.Order("component_order:Q"),
            color=alt.Color(
                "component:N",
                sort=comp_order,
                scale=alt.Scale(domain=comp_order, range=[PALETTE["accent_secondary"], "#547B86", PALETTE["negative"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("component:N", title="Cost Component"),
                alt.Tooltip("inr:Q", title="INR / Order", format=".2f"),
            ],
        )
        .transform_calculate(
            component_order="datum.component == 'Rider Cost' ? 0 : (datum.component == 'Packaging' ? 1 : 2)"
        )
    )
    rev_ticks = (
        alt.Chart(df_rev)
        .mark_point(shape="diamond", size=125, filled=True, color=PALETTE["highlight_gold"], stroke=PALETTE["bg_main"], strokeWidth=1.2)
        .encode(
            x=alt.X("city:N", sort=order, scale=alt.Scale(domain=order)),
            y="net_rev:Q",
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("net_rev:Q", title="Net Revenue / Order (₹)", format=".2f"),
                alt.Tooltip("cm:Q", title="Night CM / Order (₹)", format="+.2f"),
            ],
        )
    )
    return (bars + rev_ticks).properties(
        height=255,
        title=alt.TitleParams(
            "Fixed vs Variable Cost per Night Order",
            subtitle="Gold diamond = Net Revenue/order · Above diamond = Loss/order",
        ),
    )


def chart_orders_vs_breakeven(cities_ranked: list[dict[str, Any]], breakeven: float) -> alt.Chart:
    """City actual orders per store-night vs current-mix break-even target."""
    order = [c["city"] for c in cities_ranked]
    df = pd.DataFrame(
        [
            {
                "city": c["city"],
                "orders_per_sn": float(c["avg_orders_per_store_night"]),
                "fixed_per_order": float(c["per_order"]["fixed_night_store_cost_inr"]),
                "cm_per_order": float(c["cm_per_order_inr"]),
                "gap_to_be": float(c["avg_orders_per_store_night"]) - breakeven,
                "status": "Near Break-Even" if float(c["avg_orders_per_store_night"]) >= 38 else "Below Density Threshold",
            }
            for c in cities_ranked
        ]
    )
    y_max = max(breakeven, float(df["orders_per_sn"].max())) + 10.0
    be_rule = (
        alt.Chart(pd.DataFrame({"y": [breakeven]}))
        .mark_rule(color=PALETTE["highlight_gold"], strokeDash=[5, 4], strokeWidth=1.8)
        .encode(y="y:Q")
    )
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("city:N", sort=order, scale=alt.Scale(domain=order, paddingInner=0.38), title=None, axis=alt.Axis(labelAngle=0, labelFontSize=11.5)),
            y=alt.Y("orders_per_sn:Q", title="Avg Orders / Store-Night", scale=alt.Scale(domain=[0, y_max])),
            color=alt.Color(
                "status:N",
                scale=alt.Scale(domain=["Near Break-Even", "Below Density Threshold"], range=[PALETTE["accent_primary"], PALETTE["negative"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("orders_per_sn:Q", title="Orders / Store-Night", format=".2f"),
                alt.Tooltip("gap_to_be:Q", title="Gap vs Break-Even", format="+.2f"),
                alt.Tooltip("fixed_per_order:Q", title="Fixed Cost / Ord (₹)", format=".2f"),
                alt.Tooltip("cm_per_order:Q", title="Night CM / Ord (₹)", format="+.2f"),
            ],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(dy=-8, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(x=alt.X("city:N", sort=order, scale=alt.Scale(domain=order)), y="orders_per_sn:Q", text=alt.Text("orders_per_sn:Q", format=".2f"))
    )
    return (bars + be_rule + labels).properties(
        height=245,
        title=alt.TitleParams(
            "City Order Density vs Break-Even Target",
            subtitle=f"Dashed gold line = {breakeven:.2f} orders/store-night at current mix · 224 store-nights/city",
        ),
    )


# ---------------------------------------------------------------------------
# PAGE 3 — EXPERIMENT & NOVELTY (unique causal inference charts)
# ---------------------------------------------------------------------------
def chart_weekly_novelty(weekly_rows: list[dict[str, Any]]) -> alt.Chart:
    """Weekly free-delivery % lift (W9–W16) with Delta 95% confidence band."""
    rows = []
    for r in weekly_rows:
        lift = float(r["pct_lift"])
        lbl = f"{lift:+.2f}%" if abs(lift) < 0.5 else f"{lift:+.1f}%"
        rows.append(
            {
                "week": f"W{int(r['week_num'])}",
                "pct_lift": lift,
                "ci_lo": float(r["pct_lift_delta_ci95_low"]),
                "ci_hi": float(r["pct_lift_delta_ci95_high"]),
                "p_val": float(r["p_value_two_sided"]),
                "orders_t": int(r["orders_treatment"]),
                "orders_c": int(r["orders_control"]),
                "label_txt": lbl,
                "sig_label": "p < 0.05" if float(r["p_value_two_sided"]) < 0.05 else "NS (p ≥ 0.05)",
            }
        )
    df = pd.DataFrame(rows)
    order = [f"W{w}" for w in range(9, 17)]
    y_lo = min(-12.0, float(df["ci_lo"].min()) - 6.0)
    y_hi = max(46.0, float(df["ci_hi"].max()) + 6.0)

    zero_rule = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=PALETTE["zero_line"], strokeDash=[4, 3], strokeWidth=1.1).encode(y="y:Q")
    band = (
        alt.Chart(df)
        .mark_area(color=PALETTE["accent_primary"], opacity=0.14)
        .encode(
            x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order), title="Experiment Week (IST)", axis=alt.Axis(labelAngle=0, labelFontSize=11)),
            y=alt.Y("ci_lo:Q", title="Order % Lift vs Control", scale=alt.Scale(domain=[y_lo, y_hi]), axis=alt.Axis(tickCount=6)),
            y2="ci_hi:Q",
        )
    )
    line = alt.Chart(df).mark_line(color=PALETTE["accent_primary"], strokeWidth=2.4).encode(x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)), y="pct_lift:Q")
    points = (
        alt.Chart(df)
        .mark_circle(size=82, stroke=PALETTE["bg_section"], strokeWidth=1.4)
        .encode(
            x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)),
            y="pct_lift:Q",
            color=alt.Color(
                "sig_label:N",
                scale=alt.Scale(domain=["p < 0.05", "NS (p ≥ 0.05)"], range=[PALETTE["accent_secondary"], PALETTE["negative"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("week:N", title="Week"),
                alt.Tooltip("pct_lift:Q", title="Order Lift (%)", format="+.2f"),
                alt.Tooltip("ci_lo:Q", title="95% CI Low (%)", format="+.2f"),
                alt.Tooltip("ci_hi:Q", title="95% CI High (%)", format="+.2f"),
                alt.Tooltip("p_val:Q", title="p-value", format=".4f"),
                alt.Tooltip("orders_t:Q", title="Free Delivery Orders", format=","),
                alt.Tooltip("orders_c:Q", title="Control Orders", format=","),
            ],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(dy=-13, fontSize=10.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)), y="pct_lift:Q", text="label_txt:N")
    )
    return (zero_rule + band + line + points + labels).properties(
        height=255,
        title=alt.TitleParams(
            "Weekly Free-Delivery Lift & Novelty Decay (W9–W16)",
            subtitle="Shaded band = Delta 95% CI · Night orders / assigned user (n = 42,000)",
        ),
    )


def chart_lift_vs_margin(econ_impact: dict[str, Any], q12_itt: dict[str, Any]) -> alt.Chart:
    """Horizontal paired summary comparing % change in Orders, GMV, and Variable CM."""
    df = pd.DataFrame(
        [
            {
                "metric": "Night Orders / User",
                "pct_change": float(q12_itt["pct_lift"]),
                "ci_lo": float(q12_itt["pct_lift_delta_ci95_low"]),
                "ci_hi": float(q12_itt["pct_lift_delta_ci95_high"]),
                "label_txt": f"+{q12_itt['pct_lift']:.2f}%",
                "tone": "Positive",
            },
            {
                "metric": "Night GMV / User",
                "pct_change": float(econ_impact["night_gmv_per_user"]["pct_lift"]),
                "ci_lo": float(econ_impact["night_gmv_per_user"]["pct_lift_delta_ci95_low"]),
                "ci_hi": float(econ_impact["night_gmv_per_user"]["pct_lift_delta_ci95_high"]),
                "label_txt": f"+{econ_impact['night_gmv_per_user']['pct_lift']:.2f}%",
                "tone": "Positive",
            },
            {
                "metric": "Variable CM / User",
                "pct_change": float(econ_impact["night_variable_cm_per_user"]["pct_lift"]),
                "ci_lo": float(econ_impact["night_variable_cm_per_user"]["pct_lift_delta_ci95_low"]),
                "ci_hi": float(econ_impact["night_variable_cm_per_user"]["pct_lift_delta_ci95_high"]),
                "label_txt": f"−{abs(econ_impact['night_variable_cm_per_user']['pct_lift']):.2f}%",
                "tone": "Negative",
            },
        ]
    )
    order = ["Night Orders / User", "Night GMV / User", "Variable CM / User"]
    x_lo = min(-48.0, float(df["ci_lo"].min()) - 14.0)
    x_hi = max(30.0, float(df["ci_hi"].max()) + 12.0)

    zero_rule = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=PALETTE["zero_line"], strokeWidth=1.1).encode(x="x:Q")
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=3)
        .encode(
            y=alt.Y("metric:N", sort=order, title=None, scale=alt.Scale(domain=order, paddingInner=0.40, paddingOuter=0.25), axis=alt.Axis(labelFontSize=11.5, labelLimit=180)),
            x=alt.X("pct_change:Q", title="% Change (Free Delivery vs Control)", scale=alt.Scale(domain=[x_lo, x_hi]), axis=alt.Axis(tickCount=6)),
            color=alt.Color("tone:N", scale=alt.Scale(domain=["Positive", "Negative"], range=[PALETTE["accent_primary"], PALETTE["negative"]]), legend=None),
            tooltip=[
                alt.Tooltip("metric:N", title="8-Week ITT Metric"),
                alt.Tooltip("pct_change:Q", title="% Change", format="+.2f"),
                alt.Tooltip("ci_lo:Q", title="95% CI Low (%)", format="+.2f"),
                alt.Tooltip("ci_hi:Q", title="95% CI High (%)", format="+.2f"),
            ],
        )
    )
    err = alt.Chart(df).mark_rule(color=PALETTE["text_primary"], strokeWidth=1.6).encode(y=alt.Y("metric:N", sort=order), x="ci_lo:Q", x2="ci_hi:Q")
    labels_pos = alt.Chart(df.loc[df["pct_change"] >= 0]).mark_text(align="left", dx=6, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"]).encode(y=alt.Y("metric:N", sort=order), x="ci_hi:Q", text="label_txt:N")
    labels_neg = alt.Chart(df.loc[df["pct_change"] < 0]).mark_text(align="right", dx=-6, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"]).encode(y=alt.Y("metric:N", sort=order), x="ci_lo:Q", text="label_txt:N")

    return (zero_rule + bars + err + labels_pos + labels_neg).properties(
        height=230,
        title=alt.TitleParams(
            "Order Lift vs GMV vs Variable CM / User",
            subtitle="8-wk ITT (n = 42,000) · Error bars = Delta 95% CI",
        ),
    )


def chart_city_lift_forest(city_lift: list[dict[str, Any]]) -> alt.Chart:
    """City-level Q12 night order % lift with Delta 95% confidence intervals."""
    df = pd.DataFrame(
        [
            {
                "city": c["city"],
                "lift": float(c["pct_lift"]),
                "ci_lo": float(c["pct_lift_delta_ci95_low"]),
                "ci_hi": float(c["pct_lift_delta_ci95_high"]),
                "p_val": float(c["p_value_two_sided"]),
                "sig": "p < 0.05" if float(c["p_value_two_sided"]) < 0.05 else "NS (p ≥ 0.05)",
            }
            for c in city_lift
        ]
    ).sort_values("lift", ascending=False)
    order = df["city"].tolist()
    ns_cities = df.loc[df["p_val"] >= 0.05]
    ns_note = (
        " · " + ", ".join(f"{r.city} crosses 0% (p = {r.p_val:.4f})" for r in ns_cities.itertuples())
        if len(ns_cities) > 0
        else " · All cities p < 0.05"
    )
    x_lo = min(-5.0, float(df["ci_lo"].min()) - 4.0)
    x_hi = max(32.0, float(df["ci_hi"].max()) + 4.0)

    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=PALETTE["zero_line"], strokeDash=[4, 3]).encode(x="x:Q")
    err = alt.Chart(df).mark_rule(color=PALETTE["text_secondary"], strokeWidth=2.0).encode(
        y=alt.Y("city:N", sort=order, scale=alt.Scale(domain=order), title=None),
        x=alt.X("ci_lo:Q", title="Night Order % Lift vs Control (95% CI)", scale=alt.Scale(domain=[x_lo, x_hi])),
        x2="ci_hi:Q",
    )
    pts = alt.Chart(df).mark_circle(size=120, stroke=PALETTE["bg_section"], strokeWidth=1.5).encode(
        y=alt.Y("city:N", sort=order, scale=alt.Scale(domain=order)),
        x="lift:Q",
        color=alt.Color("sig:N", scale=alt.Scale(domain=["p < 0.05", "NS (p ≥ 0.05)"], range=[PALETTE["accent_primary"], PALETTE["highlight_gold"]]), legend=alt.Legend(title=None)),
        tooltip=[
            alt.Tooltip("city:N", title="City"),
            alt.Tooltip("lift:Q", title="Lift (%)", format="+.2f"),
            alt.Tooltip("ci_lo:Q", title="95% CI Low", format="+.2f"),
            alt.Tooltip("ci_hi:Q", title="95% CI High", format="+.2f"),
            alt.Tooltip("p_val:Q", title="p-value", format=".4f"),
        ],
    )
    lbls = alt.Chart(df).mark_text(dy=-13, fontSize=11, fontWeight=600, color=PALETTE["text_primary"]).encode(
        y=alt.Y("city:N", sort=order, scale=alt.Scale(domain=order)),
        x="lift:Q",
        text=alt.Text("lift:Q", format="+.2f"),
    )
    return (zero + err + pts + lbls).properties(
        height=230,
        title=alt.TitleParams(
            "City-Level Night Order Lift (Delta 95% CI)",
            subtitle=f"Treatment subgroup robustness{ns_note}",
        ),
    )


# ---------------------------------------------------------------------------
# PAGE 4 — OFFICIAL VS SCENARIOS (unique baseline vs counterfactual charts)
# ---------------------------------------------------------------------------
def chart_overall_scenario_delta(q6_night: dict[str, Any], static_overall: dict[str, Any]) -> alt.Chart:
    """Horizontal comparison of overall Night CM/order across official & scenario models."""
    rows = [
        {"model": "Official Primary (cost_sheet.json)", "cm": float(q6_night["per_order"]["contribution_margin_inr"]), "kind": "Official"},
        {"model": "Sensitivity: Refund −22% Margin", "cm": float(q6_night["refund_adjusted_sensitivity"]["margin_22pct_impact"]["contribution_margin_per_order_inr"]), "kind": "Sensitivity"},
        {"model": "Stress Test: Refund −100% GMV", "cm": float(q6_night["refund_adjusted_sensitivity"]["full_100pct_gmv_stress_test"]["contribution_margin_per_order_inr"]), "kind": "Sensitivity"},
        {"model": "Static ₹25 Fee (NOT a forecast)", "cm": float(static_overall["hypothetical_cm_per_order_inr"]), "kind": "Hypothetical"},
    ]
    df = pd.DataFrame(rows)
    df["label_txt"] = df["cm"].map(lambda v: _fmt_signed_inr(float(v), 2))
    order = [r["model"] for r in rows]
    x_lo = min(-42.0, float(df["cm"].min()) - 10.0)
    x_hi = max(4.0, float(df["cm"].max()) + 6.0)

    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=PALETTE["zero_line"], strokeDash=[4, 3], strokeWidth=1.2).encode(x="x:Q")
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=3)
        .encode(
            y=alt.Y("model:N", sort=order, scale=alt.Scale(domain=order, paddingInner=0.36), title=None, axis=alt.Axis(labelLimit=240, labelFontSize=11)),
            x=alt.X("cm:Q", title="Overall Night CM / Order (INR)", scale=alt.Scale(domain=[x_lo, x_hi]), axis=alt.Axis(tickCount=6)),
            color=alt.Color(
                "kind:N",
                scale=alt.Scale(domain=["Official", "Sensitivity", "Hypothetical"], range=[PALETTE["accent_primary"], PALETTE["highlight_gold"], PALETTE["accent_secondary"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("model:N", title="Model / Scenario"),
                alt.Tooltip("kind:N", title="Type"),
                alt.Tooltip("cm:Q", title="Night CM / Order (₹)", format="+.2f"),
            ],
        )
    )
    lbls = (
        alt.Chart(df)
        .mark_text(align="right", dx=-6, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(y=alt.Y("model:N", sort=order), x="cm:Q", text="label_txt:N")
    )
    return (zero + bars + lbls).properties(
        height=230,
        title=alt.TitleParams(
            "Overall Night CM / Order: Official vs Scenarios",
            subtitle="All 4 models shown on same scale · Dashed line = ₹0 break-even",
        ),
    )


def chart_scenario_comparison(cities_ranked: list[dict[str, Any]], static_by_city: list[dict[str, Any]]) -> alt.Chart:
    """Official vs Refund (−22%, −100%) vs Static-Volume ₹25 Fee by city."""
    static_map = {r["city"]: r["hypothetical_cm_per_order_inr"] for r in static_by_city}
    city_order = [c["city"] for c in cities_ranked]
    scen_order = [
        "Official Primary",
        "Refund −22% Margin",
        "Refund −100% Stress",
        "Static ₹25 Fee (Not Forecast)",
    ]
    rows = []
    for c in cities_ranked:
        city = c["city"]
        rows.append({"city": city, "scenario": scen_order[0], "cm": float(c["cm_per_order_inr"])})
        rows.append({"city": city, "scenario": scen_order[1], "cm": float(c["refund_adjusted_sensitivity"]["margin_22pct_impact"]["contribution_margin_per_order_inr"])})
        rows.append({"city": city, "scenario": scen_order[2], "cm": float(c["refund_adjusted_sensitivity"]["full_100pct_gmv_stress_test"]["contribution_margin_per_order_inr"])})
        rows.append({"city": city, "scenario": scen_order[3], "cm": float(static_map[city])})
    df = pd.DataFrame(rows)
    y_lo = float(df["cm"].min()) - 8.0
    y_hi = max(16.0, float(df["cm"].max()) + 8.0)

    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=PALETTE["zero_line"], strokeDash=[4, 3], strokeWidth=1.2).encode(y="y:Q")
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=2)
        .encode(
            x=alt.X("city:N", sort=city_order, scale=alt.Scale(domain=city_order), title=None, axis=alt.Axis(labelAngle=0, labelFontSize=11.5)),
            xOffset=alt.XOffset("scenario:N", sort=scen_order),
            y=alt.Y("cm:Q", title="Night CM / Order (INR)", scale=alt.Scale(domain=[y_lo, y_hi])),
            color=alt.Color(
                "scenario:N",
                sort=scen_order,
                scale=alt.Scale(domain=scen_order, range=[PALETTE["accent_primary"], PALETTE["highlight_gold"], PALETTE["negative"], PALETTE["accent_secondary"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("scenario:N", title="Model"),
                alt.Tooltip("cm:Q", title="Night CM / Order (INR)", format="+.2f"),
            ],
        )
    )
    return (zero + bars).properties(
        height=280,
        title=alt.TitleParams(
            "City-Level Sensitivity: Official vs Refund & Static ₹25-Fee",
            subtitle="Bengaluru & Mumbai flip positive ONLY if observed volume holds unchanged (NOT a forecast)",
        ),
    )


# ---------------------------------------------------------------------------
# PAGE 5 — TRENDS, Q1–Q12 & AUDIT (unique EDA temporal charts)
# ---------------------------------------------------------------------------
def chart_weekly_orders_16w(weekly: list[dict[str, Any]]) -> alt.Chart:
    """EDA 16-week stacked Day vs Night delivered orders."""
    order = [f"W{w['week_num']}" for w in weekly]
    rows = []
    for w in weekly:
        rows.append({"week": f"W{w['week_num']}", "band": "Day", "orders": int(w["day"])})
        rows.append({"week": f"W{w['week_num']}", "band": "Night", "orders": int(w["night"])})
    df = pd.DataFrame(rows)
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=1)
        .encode(
            x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order), title="Week (IST, W9 = Launch)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("orders:Q", title="Delivered Orders"),
            color=alt.Color("band:N", scale=alt.Scale(domain=["Day", "Night"], range=[PALETTE["accent_primary"], PALETTE["highlight_gold"]]), legend=alt.Legend(title=None)),
            tooltip=[alt.Tooltip("week:N", title="Week"), alt.Tooltip("band:N", title="Band"), alt.Tooltip("orders:Q", title="Orders", format=",")],
        )
    )
    return bars.properties(
        height=245,
        title=alt.TitleParams(
            "Weekly Delivered Orders (W1–W16, IST)",
            subtitle="Night Owl launched Week 9 (28 Sep 2026) · Day demand steady",
        ),
    )


def chart_hourly_ist(hourly: list[dict[str, Any]]) -> alt.Chart:
    """EDA post-launch hourly IST demand highlighting 04–05 zero-order gap."""
    df = pd.DataFrame(
        [
            {
                "hour": f"{int(h['hour']):02d}",
                "orders": int(h["post_orders"]),
                "band": "Night (00–03)" if int(h["hour"]) < 4 else ("Closed (04–05)" if int(h["hour"]) in (4, 5) else "Day (06–23)"),
            }
            for h in hourly
        ]
    )
    order = [f"{i:02d}" for i in range(24)]
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
        .encode(
            x=alt.X("hour:N", sort=order, scale=alt.Scale(domain=order), title="Hour of Day (IST)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("orders:Q", title="Delivered Orders (56 Days)"),
            color=alt.Color(
                "band:N",
                scale=alt.Scale(domain=["Night (00–03)", "Day (06–23)", "Closed (04–05)"], range=[PALETTE["highlight_gold"], PALETTE["accent_primary"], PALETTE["text_secondary"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[alt.Tooltip("hour:N", title="IST Hour"), alt.Tooltip("band:N", title="Band"), alt.Tooltip("orders:Q", title="Orders", format=",")],
        )
    )
    return bars.properties(
        height=240,
        title=alt.TitleParams(
            "Hourly Post-Launch Demand (IST)",
            subtitle="Zero orders observed during 04:00–05:59 IST",
        ),
    )


# ---------------------------------------------------------------------------
# PAGE 6 — BONUS: GROWTH INTELLIGENCE & FORECAST (unique bonus charts)
# ---------------------------------------------------------------------------
def chart_bonus_night_to_day(b1: dict[str, Any]) -> alt.Chart:
    """Bonus 1 cohort comparison: Night buyers vs Non-night customers (all 42,000)."""
    p = b1["primary_all_42k_day_comparison"]
    pre = b1["selection_bias_diagnostics"]["pre_launch_day_orders_per_customer"]
    rows = [
        {"metric": "Pre-Launch Day Ord/User (W1–W8)", "cohort": "Night Buyers (n=8,968)", "val": float(pre["mean_night_cohort"])},
        {"metric": "Pre-Launch Day Ord/User (W1–W8)", "cohort": "Non-Night Users (n=33,032)", "val": float(pre["mean_day_only_cohort"])},
        {"metric": "Post-Launch Day Ord/User (W9–W16)", "cohort": "Night Buyers (n=8,968)", "val": float(p["day_orders_per_customer"]["mean_night_cohort"])},
        {"metric": "Post-Launch Day Ord/User (W9–W16)", "cohort": "Non-Night Users (n=33,032)", "val": float(p["day_orders_per_customer"]["mean_day_only_cohort"])},
        {"metric": "Post-Launch Total Ord/User (Day+Night)", "cohort": "Night Buyers (n=8,968)", "val": float(p["total_orders_per_customer_day_plus_night"]["mean_night_cohort"])},
        {"metric": "Post-Launch Total Ord/User (Day+Night)", "cohort": "Non-Night Users (n=33,032)", "val": float(p["total_orders_per_customer_day_plus_night"]["mean_day_only_cohort"])},
    ]
    df = pd.DataFrame(rows)
    df["lbl"] = df["val"].map(lambda v: f"{v:.2f}")
    m_order = [
        "Pre-Launch Day Ord/User (W1–W8)",
        "Post-Launch Day Ord/User (W9–W16)",
        "Post-Launch Total Ord/User (Day+Night)",
    ]
    c_order = ["Night Buyers (n=8,968)", "Non-Night Users (n=33,032)"]
    x_hi = float(df["val"].max()) + 1.1

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=3)
        .encode(
            y=alt.Y("metric:N", sort=m_order, scale=alt.Scale(domain=m_order, paddingInner=0.30), title=None, axis=alt.Axis(labelLimit=245, labelFontSize=11)),
            yOffset=alt.YOffset("cohort:N", sort=c_order),
            x=alt.X("val:Q", title="Delivered Orders per Customer (8-Week Window)", scale=alt.Scale(domain=[0, x_hi])),
            color=alt.Color("cohort:N", sort=c_order, scale=alt.Scale(domain=c_order, range=[PALETTE["highlight_gold"], PALETTE["accent_primary"]]), legend=alt.Legend(title=None)),
            tooltip=[
                alt.Tooltip("metric:N", title="Metric"),
                alt.Tooltip("cohort:N", title="Cohort"),
                alt.Tooltip("val:Q", title="Orders / Customer", format=".4f"),
            ],
        )
    )
    lbls = (
        alt.Chart(df)
        .mark_text(align="left", dx=5, fontSize=11, fontWeight=600, color=PALETTE["text_primary"])
        .encode(
            y=alt.Y("metric:N", sort=m_order),
            yOffset=alt.YOffset("cohort:N", sort=c_order),
            x="val:Q",
            text="lbl:N",
        )
    )
    return (bars + lbls).properties(
        height=245,
        title=alt.TitleParams(
            "Night Buyers vs Non-Night Customers: Orders / User (All 42,000)",
            subtitle="Observational comparison (NOT causal) · Includes inactive customers to avoid conditioning bias",
        ),
    )


def chart_bonus_forecast(b2: dict[str, Any]) -> alt.Chart:
    """Bonus 2: W9–W16 historical weekly Night orders + W17–W20 forecast & 80/95% PIs."""
    hist = b2["weekly_historical"]
    fc = b2["weekly_forecast"]
    order = [f"W{int(r['week_num'])}" for r in hist] + [f"W{int(r['week_num'])}" for r in fc]

    pts_rows = []
    for r in hist:
        pts_rows.append({"week": f"W{int(r['week_num'])}", "orders": float(r["orders"]), "kind": "Historical Actual"})
    for r in fc:
        pts_rows.append({"week": f"W{int(r['week_num'])}", "orders": float(r["forecast_orders"]), "kind": "Forecast"})
    df_pts = pd.DataFrame(pts_rows)

    # Connect W16 actual -> W17 forecast smoothly with dashed line + PI bands
    fc_band_rows = [
        {
            "week": f"W{int(hist[-1]['week_num'])}",
            "mu": float(hist[-1]["orders"]),
            "pi80_lo": float(hist[-1]["orders"]),
            "pi80_hi": float(hist[-1]["orders"]),
            "pi95_lo": float(hist[-1]["orders"]),
            "pi95_hi": float(hist[-1]["orders"]),
        }
    ]
    for r in fc:
        fc_band_rows.append(
            {
                "week": f"W{int(r['week_num'])}",
                "mu": float(r["forecast_orders"]),
                "pi80_lo": float(r["pi80_low"]),
                "pi80_hi": float(r["pi80_high"]),
                "pi95_lo": float(r["pi95_low"]),
                "pi95_hi": float(r["pi95_high"]),
            }
        )
    df_band = pd.DataFrame(fc_band_rows)

    y_min = min(float(df_pts["orders"].min()), float(df_band["pi95_lo"].min())) - 180.0
    y_max = max(float(df_pts["orders"].max()), float(df_band["pi95_hi"].max())) + 180.0

    band95 = (
        alt.Chart(df_band)
        .mark_area(color=PALETTE["highlight_gold"], opacity=0.14)
        .encode(
            x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order), title="Week (IST)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("pi95_lo:Q", title="Weekly Delivered Night Orders", scale=alt.Scale(domain=[y_min, y_max])),
            y2="pi95_hi:Q",
        )
    )
    band80 = (
        alt.Chart(df_band)
        .mark_area(color=PALETTE["highlight_gold"], opacity=0.24)
        .encode(x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)), y="pi80_lo:Q", y2="pi80_hi:Q")
    )
    boundary = (
        alt.Chart(pd.DataFrame({"week": ["W16"]}))
        .mark_rule(color=PALETTE["accent_secondary"], strokeDash=[4, 3], strokeWidth=1.2)
        .encode(x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)))
    )
    hist_line = (
        alt.Chart(df_pts.loc[df_pts["kind"] == "Historical Actual"])
        .mark_line(color=PALETTE["accent_primary"], strokeWidth=2.5)
        .encode(x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)), y="orders:Q")
    )
    fc_line = (
        alt.Chart(df_band)
        .mark_line(color=PALETTE["highlight_gold"], strokeWidth=2.4, strokeDash=[6, 4])
        .encode(x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)), y="mu:Q")
    )
    dots = (
        alt.Chart(df_pts)
        .mark_circle(size=78, stroke=PALETTE["bg_section"], strokeWidth=1.4)
        .encode(
            x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)),
            y="orders:Q",
            color=alt.Color("kind:N", scale=alt.Scale(domain=["Historical Actual", "Forecast"], range=[PALETTE["accent_primary"], PALETTE["highlight_gold"]]), legend=alt.Legend(title=None)),
            tooltip=[alt.Tooltip("week:N", title="Week"), alt.Tooltip("kind:N", title="Series"), alt.Tooltip("orders:Q", title="Night Orders", format=",.1f")],
        )
    )
    lbls = (
        alt.Chart(df_pts)
        .mark_text(dy=-12, fontSize=10, fontWeight=600, color=PALETTE["text_primary"])
        .encode(x=alt.X("week:N", sort=order, scale=alt.Scale(domain=order)), y="orders:Q", text=alt.Text("orders:Q", format=",.0f"))
    )
    sm = b2["selected_model"]
    return (band95 + band80 + boundary + hist_line + fc_line + dots + lbls).properties(
        height=275,
        title=alt.TitleParams(
            f"Four-Week Night Demand Forecast (W17–W20) — {sm['model_label']}",
            subtitle=f"Shaded bands = 80% / 95% empirical PIs · Dashed boundary after W16 (22 Nov 2026) · CV WAPE {sm['cv_wape_pct']:.2f}%",
        ),
    )


def chart_bonus_backtest(b2: dict[str, Any]) -> alt.Chart:
    """Bonus 2 model validation comparison: 4-fold rolling-origin WAPE %."""
    rows = [
        {
            "model": r["model_label"],
            "wape": float(r["cv_7d_4fold"]["wape_pct"]),
            "mae": float(r["cv_7d_4fold"]["mae"]),
            "h14_wape": float(r["holdout_14d_w15_w16"]["wape_pct"]),
            "selected": "Selected" if r["model_key"] == b2["selected_model"]["model_key"] else "Benchmark",
        }
        for r in b2["backtest_comparison"]
    ]
    df = pd.DataFrame(rows)
    order = df.sort_values("wape")["model"].tolist()
    x_hi = float(df["wape"].max()) + 1.1

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=3)
        .encode(
            y=alt.Y("model:N", sort=order, scale=alt.Scale(domain=order, paddingInner=0.35), title=None, axis=alt.Axis(labelLimit=200, labelFontSize=11)),
            x=alt.X("wape:Q", title="4-Fold Rolling-Origin WAPE % (lower is better)", scale=alt.Scale(domain=[0, x_hi])),
            color=alt.Color("selected:N", scale=alt.Scale(domain=["Selected", "Benchmark"], range=[PALETTE["accent_primary"], "#547B86"]), legend=alt.Legend(title=None)),
            tooltip=[
                alt.Tooltip("model:N", title="Model"),
                alt.Tooltip("wape:Q", title="4-Fold 7d WAPE (%)", format=".2f"),
                alt.Tooltip("mae:Q", title="4-Fold MAE (ord/day)", format=".2f"),
                alt.Tooltip("h14_wape:Q", title="14d Holdout WAPE (%)", format=".2f"),
            ],
        )
    )
    lbls = (
        alt.Chart(df)
        .mark_text(align="left", dx=5, fontSize=11, fontWeight=600, color=PALETTE["text_primary"])
        .encode(y=alt.Y("model:N", sort=order), x="wape:Q", text=alt.Text("wape:Q", format=".2f"))
    )
    return (bars + lbls).properties(
        height=205,
        title=alt.TitleParams(
            "Time-Based Backtest Accuracy (W13–W16 Folds)",
            subtitle="Expanding-window CV, zero leakage · Trailing 14-day mean beats trend extrapolation",
        ),
    )
