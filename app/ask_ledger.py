"""Concise, conversational, data-grounded Q&A lookup for the floating Ask Ledger popup.

Design rules:
- Answers strictly what was asked using verified aggregate reports under reports/.
- Returns clean, conversational prose — NO technical metadata, file paths, or dumps.
- Never silently answers a different question just because a keyword matched.
- Asks a short clarifying question for ambiguous prompts instead of guessing.
- Never substitutes an unrelated metric when the exact figure is unavailable
  (e.g., distinct customers requesting a refund; per-city forecasts).
- Preserves essential qualifications (contribution margin vs net profit,
  static scenario vs demand forecast, observational vs causal) concisely.
"""

from __future__ import annotations

import re
from typing import Any


SUGGESTED_QUESTIONS = [
    "Which city has the lowest night contribution margin?",
    "Are night orders profitable?",
    "What is the free-delivery experiment lift?",
    "What is the break-even order volume?",
    "How does night demand vary by city?",
    "What is the night repeat rate?",
    "What is the four-week demand forecast?",
    "Do night customers order more during the day?",
]


def _inr(val: float, dec: int = 2, signed: bool = False) -> str:
    sign = "−" if val < 0 else ("+" if signed and val > 0 else "")
    return f"{sign}₹{abs(val):,.{dec}f}"


def _pct(val: float, dec: int = 2, signed: bool = True) -> str:
    sign = "−" if val < 0 else ("+" if signed and val > 0 else "")
    return f"{sign}{abs(val):.{dec}f}%"


def answer_question(query: str, data: dict[str, Any]) -> dict[str, Any]:
    """Return a concise, strictly grounded answer dict (no visible technical metadata)."""
    raw_q = (query or "").strip()
    q = raw_q.lower()
    if not q:
        return {"supported": False, "answer": "What would you like to know about Night Owl?"}

    # 0. Explicit out-of-scope / private-data guard (checked BEFORE any city/topic keywords!)
    if any(k in q for k in (
        "weather", "temperature", "rain", "stock price", "share price", "ceo",
        "phone", "email", "address", "salary", "blinkit", "zepto", "swiggy",
        "zomato", "instamart", "customer c0", "password", "api key",
    )):
        return {
            "supported": False,
            "answer": "I don't have verified data to answer that. Try asking about night margins, cities, refunds, the experiment, demand, or the four-week forecast.",
        }

    bm = data["business_metrics"]["questions"]
    ue = data["unit_economics"]
    ex = data["experiment_results"]
    sc = data["static_fee_scenarios"]["all_25_inr_fee"]
    bn = data["bonus_analyses"]
    ca = data["cleaning_audit"]

    q6n = ue["Q6"]["night"]
    q6d = ue["Q6"]["day"]
    be = float(ue["Q6"]["breakeven_orders_per_store_night_current_mix"])
    sn = ue["store_night_calendar"]
    q7 = ue["Q7"]["cities_ranked_worst_to_best"]
    q12 = ex["Q12_primary_itt"]
    nov = ex["novelty_effect"]["weekly_w9_to_w16"]
    vcm_u = ex["economic_impact_per_assigned_user"]["night_variable_cm_per_user"]
    b1 = bn["bonus_1_night_to_day"]
    b2 = bn["bonus_2_night_forecast"]

    # 0b. Direct Q1–Q12 lookup (e.g., "What is Q7?", "Q3")
    qmatch = re.search(r"\bq(1[0-2]|[1-9])\b", q)
    if qmatch and len(raw_q.split()) <= 6:
        qid = f"Q{qmatch.group(1)}"
        q_map = {
            "Q1": f"**Q1:** There are **{ca['after_cleaning_counts']['delivered_orders']:,}** cleaned delivered orders across all 16 weeks.",
            "Q2": "Q2 net GMV since launch: " + " · ".join(f"{r['rank']}. {r['city']} {_inr(r['net_gmv_inr'])}" for r in bm["Q2"]["by_city_ranked"]) + ".",
            "Q3": f"**Q3:** Night orders make up **{bm['Q3']['night_share_pct']:.2f}%** of post-launch delivered orders (**{bm['Q3']['night_orders']:,}** of **{bm['Q3']['total_orders_since_launch']:,}**).",
            "Q4": f"**Q4:** Night AOV is **{_inr(bm['Q4']['night']['aov_gross_gmv_inr'])}** and Day AOV is **{_inr(bm['Q4']['day']['aov_gross_gmv_inr'])}**.",
            "Q5": f"**Q5:** On-time delivery is **{bm['Q5']['night']['on_time_pct']:.2f}%** at night (15-min) and **{bm['Q5']['day']['on_time_pct']:.2f}%** during the day (10-min).",
            "Q6": f"**Q6:** Contribution margin is **{_inr(q6n['per_order']['contribution_margin_inr'])}**/order at night and **{_inr(q6d['per_order']['contribution_margin_inr'], signed=True)}**/order during the day.",
            "Q7": f"**Q7:** **{q7[0]['city']}** has the lowest night contribution margin at **{_inr(q7[0]['cm_per_order_inr'])}** per order.",
            "Q8": f"**Q8:** Night repeat rate is **{bm['Q8']['night_repeat_rate_pct']:.2f}%** (**{bm['Q8']['customers_with_ge2_night_orders']:,}** of **{bm['Q8']['customers_with_ge1_night_order']:,}** night buyers).",
            "Q9": f"**Q9:** Refund rate is **{bm['Q9']['night']['refund_rate_pct']:.2f}%** at night and **{bm['Q9']['day']['refund_rate_pct']:.2f}%** during the day.",
            "Q10": f"**Q10:** **{ca['duplicates']['duplicate_order_id_rows_removed']:,}** duplicate order rows were removed (**{ca['duplicates']['duplicate_order_id_rows_nontest']:,}** non-test and **{ca['duplicates']['duplicate_order_id_rows_test']:,}** test).",
            "Q11": f"**Q11:** **{ca['raw_counts']['utc_rows_ending_with_z']:,}** raw rows had timestamps stamped in UTC.",
            "Q12": f"**Q12:** Free delivery placed **{q12['night_orders_per_user_free_delivery']:.4f}** night orders/user vs **{q12['night_orders_per_user_control']:.4f}** control (**{_pct(q12['pct_lift'])}** lift).",
        }
        return {"supported": True, "answer": q_map[qid]}

    # 1. Distinct customers who requested a refund (MUST NOT substitute refund rate!)
    if "refund" in q and any(k in q for k in (
        "how many customer", "number of customer", "distinct customer", "unique customer",
        "customers requested", "users requested", "how many user", "unique user", "users got",
    )):
        n_post = bm["Q9"]["night"]["refund_order_count"] + bm["Q9"]["day"]["refund_order_count"]
        n_all = ca["after_cleaning_counts"]["refund_rows"]
        return {
            "supported": False,
            "answer": (
                f"I can't give the exact distinct customer count for refunds from the summary reports loaded here. "
                f"The reports track refunded **orders** (**{n_post:,}** since launch; **{n_all:,}** across all 16 weeks), not unique customers."
            ),
        }

    # 2. Refund order count vs rate
    if "refund" in q and any(k in q for k in ("how many", "count", "number of")) and "rate" not in q and "%" not in q and "percent" not in q:
        q9 = bm["Q9"]
        total_post = q9["night"]["refund_order_count"] + q9["day"]["refund_order_count"]
        return {
            "supported": True,
            "answer": (
                f"There were **{total_post:,}** refunded orders since launch "
                f"(**{q9['night']['refund_order_count']:,}** night and **{q9['day']['refund_order_count']:,}** day)."
            ),
        }

    if "refund" in q:
        q9 = bm["Q9"]
        return {
            "supported": True,
            "answer": (
                f"The refund rate (by GMV) is **{q9['night']['refund_rate_pct']:.2f}%** at night "
                f"and **{q9['day']['refund_rate_pct']:.2f}%** during the day."
            ),
        }

    # 3. Repeat rate / returning night customers (CHECK BEFORE Bonus 1 "night customer"!)
    if any(k in q for k in ("repeat", "retention", "come back", "came back", "reorder", "returning")):
        r = bm["Q8"]
        return {
            "supported": True,
            "answer": (
                f"**{r['night_repeat_rate_pct']:.2f}%** of night customers "
                f"(**{r['customers_with_ge2_night_orders']:,}** of **{r['customers_with_ge1_night_order']:,}**) placed 2 or more night orders."
            ),
        }

    # 4. City-specific forecast asked? Be honest — only total network forecast exists!
    forecast_words = ("forecast", "predict", "next four", "next 4", "next month", "next week", "weeks 17", "w17", "future demand", "expected next")
    city_hit = next((row for row in q7 if row["city"].lower() in q), None)
    if city_hit and (any(k in q for k in forecast_words) or ("will " in q and "demand" in q)):
        return {
            "supported": False,
            "answer": (
                f"I don't have a separate forecast for **{city_hit['city']}**. "
                f"The four-week forecast covers total network night demand (**{b2['four_week_total_forecast']:,.0f}** orders over Weeks 17–20; "
                f"95% interval **{b2['four_week_total_pi95_low']:,.0f}–{b2['four_week_total_pi95_high']:,.0f}**)."
            ),
        }

    # 5. City-specific margin queries (lowest / worst / loses most / best / named city / ranking)
    if any(k in q for k in ("worst", "lowest", "most negative", "loses the most", "biggest loss", "most loss")) and any(k in q for k in ("city", "margin", "cm", "perform", "night", "order")):
        w = q7[0]
        return {
            "supported": True,
            "answer": f"**{w['city']}** has the lowest night contribution margin at **{_inr(w['cm_per_order_inr'])}** per order.",
        }

    if any(k in q for k in ("best", "highest", "closest")) and any(k in q for k in ("city", "margin", "cm", "break", "perform")):
        b = q7[-1]
        return {
            "supported": True,
            "answer": f"**{b['city']}** is closest to break-even at **{_inr(b['cm_per_order_inr'])}** per night order.",
        }

    if city_hit:
        if any(k in q for k in ("fee", "25", "₹25")):
            st_row = next(r for r in sc["by_city"] if r["city"] == city_hit["city"])
            return {
                "supported": True,
                "answer": (
                    f"If volume stayed unchanged, a ₹25 night fee would put **{city_hit['city']}** at "
                    f"**{_inr(st_row['hypothetical_cm_per_order_inr'], signed=True)}** per order (not a demand forecast)."
                ),
            }
        if any(k in q for k in ("gmv", "revenue")):
            g_row = next(r for r in bm["Q2"]["by_city_ranked"] if r["city"] == city_hit["city"])
            return {
                "supported": True,
                "answer": f"**{city_hit['city']}** generated **{_inr(g_row['net_gmv_inr'])}** in net GMV since launch (rank #{g_row['rank']}).",
            }
        if any(k in q for k in ("order", "demand", "volume")):
            return {
                "supported": True,
                "answer": f"**{city_hit['city']}** had **{city_hit['delivered_orders']:,}** delivered night orders (**{city_hit['avg_orders_per_store_night']:.2f}** per store-night).",
            }
        return {
            "supported": True,
            "answer": (
                f"**{city_hit['city']}** has a night contribution margin of **{_inr(city_hit['cm_per_order_inr'])}** per order "
                f"(**{city_hit['avg_orders_per_store_night']:.2f}** orders per store-night)."
            ),
        }

    if ("rank" in q or "all cit" in q or "by city" in q) and any(k in q for k in ("margin", "cm", "profit")):
        ranked = " · ".join(f"{c['city']} {_inr(c['cm_per_order_inr'])}" for c in q7)
        return {"supported": True, "answer": f"Night contribution margin per order: {ranked}."}

    # 6. Four-week demand forecast (network total)
    if any(k in q for k in forecast_words):
        return {
            "supported": True,
            "answer": (
                f"Night demand is forecast at **{b2['four_week_total_forecast']:,.0f}** orders over Weeks 17–20 "
                f"(about **{b2['weekly_forecast'][0]['forecast_orders']:,.0f}/week**, 95% interval "
                f"**{b2['four_week_total_pi95_low']:,.0f}–{b2['four_week_total_pi95_high']:,.0f}**), assuming no policy change."
            ),
        }

    # 7. Night-to-day customer behaviour (Bonus 1)
    if any(k in q for k in ("during the day", "also order", "night customer", "night buyer", "daytime", "cohort", "cannibal")):
        d_ord = b1["primary_all_42k_day_comparison"]["day_orders_per_customer"]
        return {
            "supported": True,
            "answer": (
                f"No. Night buyers averaged **{d_ord['mean_night_cohort']:.2f}** daytime orders versus "
                f"**{d_ord['mean_day_only_cohort']:.2f}** for non-night customers (**{_pct(d_ord['pct_diff'])}**, not statistically significant). "
                "This is an observational comparison, not proof of no effect."
            ),
        }

    # 8. Break-even volume
    if any(k in q for k in ("break-even", "breakeven", "break even", "store-night", "store night")):
        actual = q6n["delivered_orders"] / sn["total_eligible_store_nights"]
        return {
            "supported": True,
            "answer": (
                f"Night Owl needs **{be:.2f}** orders per store-night to break even at the current mix, "
                f"versus **{actual:.2f}** actual."
            ),
        }

    # 9. Experiment lift, novelty decay & margin impact
    if any(k in q for k in ("week 16", "w16", "novelty", "fade", "decay")):
        return {
            "supported": True,
            "answer": (
                f"Free-delivery lift dropped from **{_pct(nov[0]['pct_lift'])}** in Week 9 to "
                f"**{_pct(nov[-1]['pct_lift'])}** in Week 16 (not statistically significant)."
            ),
        }

    if any(k in q for k in ("experiment", "free delivery", "free-delivery", "treatment", "control", "itt")) and any(k in q for k in ("margin", "cm", "money", "cost", "loss", "profit", "profitability", "profitable")):
        prefix = "No. " if q.startswith(("did ", "does ", "is ", "was ", "are ")) else ""
        return {
            "supported": True,
            "answer": (
                f"{prefix}Free delivery lowered 8-week night variable contribution margin by **{_inr(vcm_u['abs_diff'], signed=True)}** "
                f"per assigned user (**{_pct(vcm_u['pct_lift'])}**)."
            ),
        }

    if any(k in q for k in ("experiment", "lift", "free delivery", "free-delivery", "treatment", "control")):
        return {
            "supported": True,
            "answer": (
                f"Free delivery lifted night orders by **{_pct(q12['pct_lift'])}** overall "
                f"(**{q12['night_orders_per_user_free_delivery']:.4f}** vs **{q12['night_orders_per_user_control']:.4f}** per user), "
                f"though lift faded to **{_pct(nov[-1]['pct_lift'])}** by Week 16."
            ),
        }

    # 10. Static ₹25 fee scenario
    if any(k in q for k in ("₹25", "25 fee", "restore fee", "delivery fee", "scenario", "pricing")):
        ov = sc["overall_night"]
        return {
            "supported": True,
            "answer": (
                f"If order volume stayed unchanged, a ₹25 night delivery fee would narrow the overall loss to "
                f"**{_inr(ov['hypothetical_cm_per_order_inr'])}** per order (this is a static illustration, not a demand forecast)."
            ),
        }

    # 11. Profitability / Night vs Day comparison / Variable CM
    if "variable" in q and any(k in q for k in ("margin", "cm")):
        return {
            "supported": True,
            "answer": (
                f"Before fixed night-store costs, night orders earn **{_inr(q6n['per_order']['variable_cm_before_fixed_inr'], signed=True)}** "
                "per order in variable contribution margin."
            ),
        }

    if "night" in q and "day" in q and any(k in q for k in ("margin", "margins", "cm", "profit", "profitable", "compare")):
        return {
            "supported": True,
            "answer": (
                f"Night orders lose **{_inr(q6n['per_order']['contribution_margin_inr'])}** per order "
                f"versus **{_inr(q6d['per_order']['contribution_margin_inr'], signed=True)}** per order during the day "
                "(contribution margin after fixed night-store costs)."
            ),
        }

    if "day" in q and any(k in q for k in ("margin", "cm", "profitable", "profit", "make", "earn")) and "night" not in q:
        return {
            "supported": True,
            "answer": (
                f"Day orders earn **{_inr(q6d['per_order']['contribution_margin_inr'], signed=True)}** per order "
                f"in contribution margin (**{_inr(q6d['total_contribution_margin_inr'], 0, signed=True)}** total)."
            ),
        }

    if any(k in q for k in ("profitable", "profit", "burn", "lose money", "losing money", "contribution margin", "night cm")):
        prefix = "No. " if q.startswith(("are ", "is ", "did ", "does ", "was ")) else ""
        return {
            "supported": True,
            "answer": (
                f"{prefix}Night orders lose **{_inr(q6n['per_order']['contribution_margin_inr'])}** per order in contribution margin "
                f"(**{_inr(q6n['total_contribution_margin_inr'], 0)}** total) after fixed night-store costs."
            ),
        }

    # 12. City demand / Net GMV
    if any(k in q for k in ("vary by city", "night demand", "orders by city", "demand by city")):
        ord_str = " · ".join(f"{c['city']} {c['delivered_orders']:,}" for c in sorted(q7, key=lambda x: -x["delivered_orders"]))
        return {"supported": True, "answer": f"Night delivered orders by city: {ord_str} (**{q6n['delivered_orders']:,}** total)."}

    if "gmv" in q:
        if "city" in q or "rank" in q:
            g_str = " · ".join(f"{r['rank']}. {r['city']} {_inr(r['net_gmv_inr'], 0)}" for r in bm["Q2"]["by_city_ranked"])
            return {"supported": True, "answer": f"Net GMV since launch: {g_str}."}
        return {"supported": True, "answer": f"Total net GMV since launch is **{_inr(bm['Q2']['overall']['net_gmv_inr'])}**."}

    # 13. AOV & On-time SLA
    if any(k in q for k in ("aov", "average order", "basket")):
        q4 = bm["Q4"]
        n_aov = float(q4["night"]["aov_gross_gmv_inr"])
        d_aov = float(q4["day"]["aov_gross_gmv_inr"])
        return {
            "supported": True,
            "answer": (
                f"Night AOV is **{_inr(n_aov)}** vs **{_inr(d_aov)}** during the day — "
                f"a difference of **{_inr(n_aov - d_aov, signed=True)}** per order (**{_pct(100.0 * (n_aov / d_aov - 1.0))}**)."
            ),
        }

    if any(k in q for k in ("on-time", "on time", "sla", "late", "delivery time")):
        q5 = bm["Q5"]
        return {
            "supported": True,
            "answer": f"On-time delivery is **{q5['night']['on_time_pct']:.2f}%** at night (15-min promise) and **{q5['day']['on_time_pct']:.2f}%** during the day (10-min promise).",
        }

    # 14. Night order share / total delivered orders / data quality
    if "share" in q and "night" in q:
        q3 = bm["Q3"]
        return {"supported": True, "answer": f"Night orders make up **{q3['night_share_pct']:.2f}%** of post-launch delivered orders (**{q3['night_orders']:,}** of **{q3['total_orders_since_launch']:,}**)."}

    if "duplicate" in q:
        d = ca["duplicates"]
        return {"supported": True, "answer": f"**{d['duplicate_order_id_rows_removed']:,}** duplicate order rows were removed (**{d['duplicate_order_id_rows_nontest']:,}** non-test and **{d['duplicate_order_id_rows_test']:,}** test)."}

    if "utc" in q or "timezone" in q:
        return {"supported": True, "answer": f"**{ca['raw_counts']['utc_rows_ending_with_z']:,}** raw rows had timestamps stamped in UTC."}

    if any(k in q for k in ("delivered orders", "total orders", "cleaned orders")):
        return {"supported": True, "answer": f"There are **{ca['after_cleaning_counts']['delivered_orders']:,}** cleaned delivered orders across all 16 weeks (**{bm['Q3']['total_orders_since_launch']:,}** since launch)."}

    # 15. Ambiguous short prompts — ask a short clarifying question instead of guessing!
    if any(w in q for w in ("margin", "cm", "city", "cities", "orders", "demand", "night", "day", "results", "help", "summary")):
        if len(raw_q.split()) <= 3:
            if "margin" in q or "cm" in q:
                return {"supported": False, "answer": "Do you mean night vs day contribution margin overall, the lowest city, or the free-delivery experiment's margin impact?"}
            if "city" in q or "cities" in q:
                return {"supported": False, "answer": "Would you like city rankings by night margin, net GMV, or delivered night orders?"}
            if "order" in q or "demand" in q:
                return {"supported": False, "answer": "Do you mean total delivered orders, night orders by city, or the four-week demand forecast?"}
            return {"supported": False, "answer": "Could you be a bit more specific? For example, ask about night profitability, the worst city, experiment lift, or the four-week forecast."}

    # 16. Unsupported / out-of-scope
    return {
        "supported": False,
        "answer": "I don't have verified data to answer that. Try asking about night margins, cities, refunds, the experiment, demand, or the four-week forecast.",
    }
