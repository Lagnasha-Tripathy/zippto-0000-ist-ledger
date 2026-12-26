"""Responsive Altair chart builders styled with the midnight-ocean palette.

Design rules:
- Zero fixed bar pixel widths (uses proportional paddingInner so charts stay
  balanced at both expanded-sidebar laptop widths and full-width monitors).
- Concise, unclipped labels; compact horizontal legends; clean interactive tooltips.
- Reads verified Phase 4/5 JSON dicts verbatim without silent recalculation.
"""

from __future__ import annotations

from typing import Any

import altair as alt
import pandas as pd

from theme import PALETTE


def chart_night_margin_bridge(night_per_order: dict[str, Any]) -> alt.Chart:
    """Dominant full-width Night per-order contribution margin bridge (official Q6)."""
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
        if kind in ("Subtotal", "Final"):
            txt = f"₹{val:.2f}" if val >= 0 else f"−₹{abs(val):.2f}"
        elif val >= 0:
            txt = f"+₹{val:.2f}"
        else:
            txt = f"−₹{abs(val):.2f}"
        rows.append(
            {
                "step": label,
                "y0": start,
                "y1": end,
                "value": val,
                "label_txt": txt,
                "label_y": hi + 5.5 if val >= 0 else lo - 7.5,
                "kind": kind,
            }
        )
    df = pd.DataFrame(rows)
    step_order = [s[0] for s in steps]

    connectors = pd.DataFrame(
        [
            {"x": steps[i][0], "x2": steps[i + 1][0], "y": steps[i][2]}
            for i in range(len(steps) - 1)
        ]
    )

    color_scale = alt.Scale(
        domain=["Revenue", "Cost", "Subtotal", "Final"],
        range=[
            PALETTE["accent_primary"],
            PALETTE["negative"],
            PALETTE["highlight_gold"],
            PALETTE["negative"],
        ],
    )

    zero_rule = (
        alt.Chart(pd.DataFrame({"y": [0]}))
        .mark_rule(color=PALETTE["zero_line"], strokeWidth=1.1)
        .encode(y="y:Q")
    )

    conn_rules = (
        alt.Chart(connectors)
        .mark_rule(color="rgba(145, 171, 181, 0.34)", strokeDash=[2, 2], strokeWidth=1.0)
        .encode(
            x=alt.X("x:N", sort=step_order, scale=alt.Scale(domain=step_order)),
            x2="x2:N",
            y="y:Q",
        )
    )

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=3)
        .encode(
            x=alt.X(
                "step:N",
                sort=step_order,
                title=None,
                scale=alt.Scale(domain=step_order, paddingInner=0.34, paddingOuter=0.20),
                axis=alt.Axis(labelAngle=0, labelFontSize=11.5, labelLimit=140),
            ),
            y=alt.Y(
                "y0:Q",
                title="INR per Delivered Night Order",
                scale=alt.Scale(domain=[-36, 134]),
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
        .mark_text(fontSize=12, fontWeight=600, color=PALETTE["text_primary"])
        .encode(
            x=alt.X("step:N", sort=step_order, scale=alt.Scale(domain=step_order)),
            y=alt.Y("label_y:Q"),
            text="label_txt:N",
        )
    )

    return (bars + conn_rules + zero_rule + labels).properties(
        height=315,
        title=alt.TitleParams(
            "Night Margin Bridge (INR per Delivered Order)",
            subtitle="Official cost_sheet.json · 29,343 delivered night orders (00:00–03:59 IST) · 28 Sep–22 Nov 2026",
        ),
    )


def chart_city_night_cm(
    cities_ranked: list[dict[str, Any]],
    selected_city: str = "All Cities",
) -> alt.Chart:
    """Horizontal bar chart of Q7 City Night CM/order ranked worst to best."""
    df = pd.DataFrame(
        [
            {
                "city": row["city"],
                "cm_per_order": float(row["cm_per_order_inr"]),
                "orders_per_sn": float(row["avg_orders_per_store_night"]),
                "delivered_orders": int(row["delivered_orders"]),
                "total_cm": float(row["total_contribution_margin_inr"]),
                "fixed_per_order": float(row["per_order"]["fixed_night_store_cost_inr"]),
                "label_txt": f"−₹{abs(row['cm_per_order_inr']):.2f}",
                "color_key": (
                    "Muted"
                    if not (selected_city == "All Cities" or row["city"] == selected_city)
                    else ("High Drag" if float(row["cm_per_order_inr"]) < -25 else "Near Break-Even")
                ),
            }
            for row in cities_ranked
        ]
    )
    order = [r["city"] for r in cities_ranked]

    zero_rule = (
        alt.Chart(pd.DataFrame({"x": [0]}))
        .mark_rule(color=PALETTE["accent_secondary"], strokeDash=[4, 3], strokeWidth=1.2)
        .encode(x="x:Q")
    )

    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusBottomLeft=3)
        .encode(
            y=alt.Y(
                "city:N",
                sort=order,
                title=None,
                scale=alt.Scale(paddingInner=0.38, paddingOuter=0.22),
                axis=alt.Axis(labelFontSize=12),
            ),
            x=alt.X(
                "cm_per_order:Q",
                title="Night CM / Order (INR)",
                scale=alt.Scale(domain=[-66, 6]),
                axis=alt.Axis(tickCount=5),
            ),
            color=alt.Color(
                "color_key:N",
                scale=alt.Scale(
                    domain=["High Drag", "Near Break-Even", "Muted"],
                    range=[
                        PALETTE["negative"],
                        PALETTE["highlight_gold"],
                        "rgba(145, 171, 181, 0.24)",
                    ],
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("cm_per_order:Q", title="CM / Order (INR)", format=".2f"),
                alt.Tooltip("total_cm:Q", title="Total Night CM (INR)", format=",.2f"),
                alt.Tooltip("delivered_orders:Q", title="Night Orders", format=","),
                alt.Tooltip("orders_per_sn:Q", title="Orders / Store-Night", format=".2f"),
                alt.Tooltip("fixed_per_order:Q", title="Fixed Cost / Ord (INR)", format=".2f"),
            ],
        )
    )

    labels = (
        alt.Chart(df)
        .mark_text(align="right", dx=-6, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(
            y=alt.Y("city:N", sort=order),
            x=alt.X("cm_per_order:Q"),
            text="label_txt:N",
            opacity=alt.condition(
                alt.datum.color_key == "Muted",
                alt.value(0.38),
                alt.value(1.0),
            ),
        )
    )

    return (zero_rule + bars + labels).properties(
        height=230,
        title=alt.TitleParams(
            "City Night CM / Order (Q7)",
            subtitle="Ranked worst → best · Dashed line = ₹0 break-even",
        ),
    )


def chart_weekly_novelty(weekly_rows: list[dict[str, Any]]) -> alt.Chart:
    """Weekly free-delivery % lift (W9–W16) with Delta 95% confidence band."""
    df = pd.DataFrame(
        [
            {
                "week": f"W{int(r['week_num'])}",
                "pct_lift": float(r["pct_lift"]),
                "ci_lo": float(r["pct_lift_delta_ci95_low"]),
                "ci_hi": float(r["pct_lift_delta_ci95_high"]),
                "p_val": float(r["p_value_two_sided"]),
                "orders_t": int(r["orders_treatment"]),
                "orders_c": int(r["orders_control"]),
                "sig_label": "p < 0.05" if float(r["p_value_two_sided"]) < 0.05 else "NS (p ≥ 0.05)",
            }
            for r in weekly_rows
        ]
    )
    order = [f"W{w}" for w in range(9, 17)]

    zero_rule = (
        alt.Chart(pd.DataFrame({"y": [0]}))
        .mark_rule(color=PALETTE["zero_line"], strokeDash=[4, 3], strokeWidth=1.1)
        .encode(y="y:Q")
    )

    band = (
        alt.Chart(df)
        .mark_area(color=PALETTE["accent_primary"], opacity=0.14)
        .encode(
            x=alt.X("week:N", sort=order, title="Experiment Week (IST)"),
            y=alt.Y(
                "ci_lo:Q",
                title="Order % Lift vs Control",
                scale=alt.Scale(domain=[-14, 52]),
                axis=alt.Axis(tickCount=6),
            ),
            y2="ci_hi:Q",
        )
    )

    line = (
        alt.Chart(df)
        .mark_line(color=PALETTE["accent_primary"], strokeWidth=2.4)
        .encode(x=alt.X("week:N", sort=order), y="pct_lift:Q")
    )

    points = (
        alt.Chart(df)
        .mark_circle(size=78, stroke=PALETTE["bg_section"], strokeWidth=1.4)
        .encode(
            x=alt.X("week:N", sort=order),
            y="pct_lift:Q",
            color=alt.Color(
                "sig_label:N",
                scale=alt.Scale(
                    domain=["p < 0.05", "NS (p ≥ 0.05)"],
                    range=[PALETTE["accent_secondary"], PALETTE["negative"]],
                ),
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
        .mark_text(dy=-12, fontSize=10.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(
            x=alt.X("week:N", sort=order),
            y="pct_lift:Q",
            text=alt.Text("pct_lift:Q", format="+.1f"),
        )
    )

    return (zero_rule + band + line + points + labels).properties(
        height=245,
        title=alt.TitleParams(
            "Weekly Free-Delivery Lift & Novelty Decay (W9–W16)",
            subtitle="Shaded band = Delta 95% CI · Night orders / assigned user",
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
                sort=order,
                title=None,
                scale=alt.Scale(domain=order, paddingInner=0.40, paddingOuter=0.25),
                axis=alt.Axis(labelFontSize=11.5, labelLimit=180),
            ),
            x=alt.X(
                "pct_change:Q",
                title="% Change (Free Delivery vs Control)",
                scale=alt.Scale(domain=[-48, 34]),
                axis=alt.Axis(tickCount=5),
            ),
            color=alt.Color(
                "tone:N",
                scale=alt.Scale(
                    domain=["Positive", "Negative"],
                    range=[PALETTE["accent_primary"], PALETTE["negative"]],
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("metric:N", title="8-Week ITT Metric"),
                alt.Tooltip("pct_change:Q", title="% Change", format="+.2f"),
                alt.Tooltip("ci_lo:Q", title="95% CI Low (%)", format="+.2f"),
                alt.Tooltip("ci_hi:Q", title="95% CI High (%)", format="+.2f"),
            ],
        )
    )

    err = (
        alt.Chart(df)
        .mark_rule(color=PALETTE["text_primary"], strokeWidth=1.6)
        .encode(y=alt.Y("metric:N", sort=order), x="ci_lo:Q", x2="ci_hi:Q")
    )

    labels_pos = (
        alt.Chart(df.loc[df["pct_change"] >= 0])
        .mark_text(align="left", dx=6, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(y=alt.Y("metric:N", sort=order), x=alt.X("ci_hi:Q"), text="label_txt:N")
    )

    labels_neg = (
        alt.Chart(df.loc[df["pct_change"] < 0])
        .mark_text(align="right", dx=-6, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"])
        .encode(y=alt.Y("metric:N", sort=order), x=alt.X("ci_lo:Q"), text="label_txt:N")
    )

    return (zero_rule + bars + err + labels_pos + labels_neg).properties(
        height=245,
        title=alt.TitleParams(
            "Order Lift vs Variable CM / User",
            subtitle="8-wk ITT (n = 42,000) · Error bars = Delta 95% CI",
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
                "status": "Near Break-Even" if float(c["avg_orders_per_store_night"]) >= 38 else "Below Density Threshold",
            }
            for c in cities_ranked
        ]
    )
    be_rule = alt.Chart(pd.DataFrame({"y": [breakeven]})).mark_rule(
        color=PALETTE["highlight_gold"], strokeDash=[5, 4], strokeWidth=1.8
    ).encode(y="y:Q")
    be_text = alt.Chart(pd.DataFrame({"y": [breakeven], "txt": [f"Break-even: {breakeven:.2f}"]})).mark_text(
        align="right", dx=-4, dy=-8, fontSize=11, fontWeight=600, color=PALETTE["highlight_gold"]
    ).encode(y="y:Q", text="txt:N", x=alt.value(500))
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("city:N", sort=order, scale=alt.Scale(domain=order, paddingInner=0.38), title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("orders_per_sn:Q", title="Avg Orders / Store-Night", scale=alt.Scale(domain=[0, 56])),
            color=alt.Color(
                "status:N",
                scale=alt.Scale(domain=["Near Break-Even", "Below Density Threshold"], range=[PALETTE["accent_primary"], PALETTE["negative"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("orders_per_sn:Q", title="Orders / Store-Night", format=".2f"),
                alt.Tooltip("fixed_per_order:Q", title="Fixed Cost / Order (INR)", format=".2f"),
            ],
        )
    )
    labels = alt.Chart(df).mark_text(dy=-8, fontSize=11.5, fontWeight=600, color=PALETTE["text_primary"]).encode(
        x=alt.X("city:N", sort=order, scale=alt.Scale(domain=order)),
        y="orders_per_sn:Q",
        text=alt.Text("orders_per_sn:Q", format=".2f"),
    )
    return (bars + be_rule + labels).properties(
        height=255,
        title=alt.TitleParams(
            "Orders / Store-Night vs Break-Even",
            subtitle=f"Dashed gold line = {breakeven:.2f} orders/store-night required at current fee mix",
        ),
    )


def chart_m2_city_hour_band(m2_df: pd.DataFrame) -> alt.Chart:
    """M2 contribution margin per order across all City × Hour Band combinations."""
    band_order = ["Night (00–03 IST)", "Day Shoulder (22–23 IST)", "Day Core (06–21 IST)"]
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=PALETTE["zero_line"], strokeWidth=1.1).encode(y="y:Q")
    bars = (
        alt.Chart(m2_df)
        .mark_bar(cornerRadius=3)
        .encode(
            x=alt.X("city:N", title=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("hour_band:N", sort=band_order),
            y=alt.Y("cm_per_order_inr:Q", title="CM / Order (INR)", scale=alt.Scale(domain=[-64, 112])),
            color=alt.Color(
                "hour_band:N",
                sort=band_order,
                scale=alt.Scale(domain=band_order, range=[PALETTE["negative"], PALETTE["highlight_gold"], PALETTE["accent_primary"]]),
                legend=alt.Legend(title=None),
            ),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip("hour_band:N", title="Hour Band"),
                alt.Tooltip("delivered_orders:Q", title="Orders", format=","),
                alt.Tooltip("net_revenue_inr:Q", title="Net Revenue (INR)", format=",.2f"),
                alt.Tooltip("fixed_night_store_cost_inr:Q", title="Fixed Cost (INR)", format=",.2f"),
                alt.Tooltip("cm_per_order_inr:Q", title="CM / Order (INR)", format=".2f"),
            ],
        )
    )
    return (zero + bars).properties(
        height=280,
        title=alt.TitleParams(
            "Contribution Margin / Order by City & Hour Band (M2)",
            subtitle="Fixed night store cost (₹2,300 × 224 store-nights/city) applies exclusively to Night (00–03 IST)",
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
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=PALETTE["zero_line"], strokeDash=[4, 3]).encode(x="x:Q")
    err = alt.Chart(df).mark_rule(color=PALETTE["text_secondary"], strokeWidth=2.0).encode(
        y=alt.Y("city:N", sort=order, scale=alt.Scale(domain=order), title=None),
        x=alt.X("ci_lo:Q", title="Night Order % Lift vs Control (95% CI)", scale=alt.Scale(domain=[-6, 38])),
        x2="ci_hi:Q",
    )
    pts = alt.Chart(df).mark_circle(size=120, stroke=PALETTE["bg_section"], strokeWidth=1.5).encode(
        y=alt.Y("city:N", sort=order, scale=alt.Scale(domain=order)),
        x="lift:Q",
        color=alt.Color(
            "sig:N",
            scale=alt.Scale(domain=["p < 0.05", "NS (p ≥ 0.05)"], range=[PALETTE["accent_primary"], PALETTE["highlight_gold"]]),
            legend=alt.Legend(title=None),
        ),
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
        text=alt.Text("lift:Q", format="+.1f"),
    )
    return (zero + err + pts + lbls).properties(
        height=230,
        title=alt.TitleParams(
            "City-Level Night Order Lift (Delta 95% CI)",
            subtitle="All 42,000 assigned users · Hyderabad crosses 0% (p = 0.0557)",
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

    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=PALETTE["zero_line"], strokeDash=[4, 3], strokeWidth=1.2).encode(y="y:Q")
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadius=2)
        .encode(
            x=alt.X("city:N", sort=city_order, scale=alt.Scale(domain=city_order), title=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("scenario:N", sort=scen_order),
            y=alt.Y("cm:Q", title="Night CM / Order (INR)", scale=alt.Scale(domain=[-72, 22])),
            color=alt.Color(
                "scenario:N",
                sort=scen_order,
                scale=alt.Scale(
                    domain=scen_order,
                    range=[PALETTE["accent_primary"], PALETTE["highlight_gold"], PALETTE["negative"], PALETTE["accent_secondary"]],
                ),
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
        height=290,
        title=alt.TitleParams(
            "Official Night CM vs Refund & Static ₹25-Fee Scenarios",
            subtitle="Static ₹25-fee scenario assumes unchanged observed volume (NOT a demand forecast)",
        ),
    )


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
            tooltip=[alt.Tooltip("week:N"), alt.Tooltip("band:N"), alt.Tooltip("orders:Q", format=",")],
        )
    )
    return bars.properties(
        height=245,
        title=alt.TitleParams(
            "Weekly Delivered Orders (Weeks 1–16, IST)",
            subtitle="Night Owl launched Week 9 (28 Sep 2026) · Day demand remains steady",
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
            tooltip=[alt.Tooltip("hour:N", title="IST Hour"), alt.Tooltip("band:N", title="Band"), alt.Tooltip("orders:Q", format=",")],
        )
    )
    return bars.properties(
        height=240,
        title=alt.TitleParams(
            "Hourly Post-Launch Demand (IST)",
            subtitle="Zero orders observed during 04:00–05:59 IST",
        ),
    )

