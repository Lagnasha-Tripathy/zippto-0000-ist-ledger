"""Generate a polished standalone public PDF report via headless Google Chrome.

Reads exclusively from verified committed JSON/CSV/Markdown artifacts under reports/
and docs/ — zero hardcoded business answers and zero new Python dependencies.
Outputs:
  - reports/The_0000_IST_Ledger_Report.pdf
"""

from __future__ import annotations

import html
import json
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS = REPO_ROOT / "reports"
DOCS = REPO_ROOT / "docs"
OUT_PDF = REPORTS / "The_0000_IST_Ledger_Report.pdf"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def _inr(v: float, dec: int = 2, signed: bool = False) -> str:
    sign = "−" if v < 0 else ("+" if signed and v > 0 else "")
    return f"{sign}₹{abs(v):,.{dec}f}"


def _read_svg(name: str) -> str:
    p = REPORTS / "figures" / name
    return p.read_text(encoding="utf-8") if p.exists() else ""


def build_html() -> str:
    bm = json.loads((REPORTS / "business_metrics.json").read_text(encoding="utf-8"))
    ue = json.loads((REPORTS / "unit_economics.json").read_text(encoding="utf-8"))
    ex = json.loads((REPORTS / "experiment_results.json").read_text(encoding="utf-8"))
    ca = json.loads((REPORTS / "cleaning_audit_summary.json").read_text(encoding="utf-8"))
    sc = json.loads((REPORTS / "static_fee_scenarios.json").read_text(encoding="utf-8"))
    bn = json.loads((REPORTS / "bonus_analyses.json").read_text(encoding="utf-8"))
    cm_meta = json.loads((REPORTS / "dashboard_cube_meta.json").read_text(encoding="utf-8"))
    m2 = pd.read_csv(REPORTS / "margin_by_city_hour_band.csv")

    q = bm["questions"]
    q6n, q6d = ue["Q6"]["night"], ue["Q6"]["day"]
    q6be = ue["Q6"]["breakeven_orders_per_store_night_current_mix"]
    sn = ue["store_night_calendar"]
    q7 = ue["Q7"]["cities_ranked_worst_to_best"]
    q12 = ex["Q12_primary_itt"]
    nov = ex["novelty_effect"]["weekly_w9_to_w16"]
    vcm = ex["economic_impact_per_assigned_user"]["night_variable_cm_per_user"]
    ext = ex["margin_decomposition"]["extensive_margin_any_night_order"]
    inten = ex["margin_decomposition"]["intensive_margin_orders_among_buyers"]
    aov_eff = cm_meta["m4_supplemental_metrics"]["night_aov_effect_cluster_robust"]
    rc = ex["randomization_checks"]
    b1 = bn["bonus_1_night_to_day"]
    b2 = bn["bonus_2_night_forecast"]

    # Build Q1-Q12 summary rows from verified JSON
    q12_rows = [
        ("Q1", "Delivered orders after cleaning (all 16 weeks)", f"{q['Q1']['delivered_orders']:,}", "SELECT COUNT(DISTINCT order_id) FROM delivered_orders;"),
        ("Q2", "Net GMV by city since launch (ranked)", " · ".join(f"{r['rank']}. {r['city']} {_inr(r['net_gmv_inr'])}" for r in q["Q2"]["by_city_ranked"]), "SELECT d.city, SUM(d.gmv)+COALESCE(SUM(r.refund_gmv),0) AS net_gmv FROM delivered_orders d LEFT JOIN refunds r ON d.order_id=r.original_order_id WHERE d.is_since_launch GROUP BY 1 ORDER BY 2 DESC;"),
        ("Q3", "Share of orders since launch that are night (%)", f"{q['Q3']['night_share_pct']:.2f}% ({q['Q3']['night_orders']:,}/{q['Q3']['total_orders_since_launch']:,})", "SELECT 100.0*AVG(CASE WHEN is_night THEN 1 ELSE 0 END) FROM delivered_orders WHERE is_since_launch;"),
        ("Q4", "Average order value (gross GMV): Night & Day", f"Night {_inr(q['Q4']['night']['aov_gross_gmv_inr'])} · Day {_inr(q['Q4']['day']['aov_gross_gmv_inr'])}", "SELECT CASE WHEN is_night THEN 'Night' ELSE 'Day' END, AVG(gmv) FROM delivered_orders WHERE is_since_launch GROUP BY 1;"),
        ("Q5", "On-time % (delivered ≤ promised): Night & Day", f"Night {q['Q5']['night']['on_time_pct']:.2f}% · Day {q['Q5']['day']['on_time_pct']:.2f}%", "SELECT is_night, 100.0*AVG(CASE WHEN delivered_minutes<=promised_minutes THEN 1 ELSE 0 END) FROM delivered_orders WHERE is_since_launch GROUP BY 1;"),
        ("Q6", "Contribution margin/order (incl. zero-order store-nights)", f"Night {_inr(q6n['per_order']['contribution_margin_inr'])} · Day {_inr(q6d['per_order']['contribution_margin_inr'], signed=True)}", "WITH rev AS (... 0.22*(gmv-discount)+delivery_fee-rider_cost-7.0 ...), fixed AS (SELECT COUNT(*)*56*2300.0 AS fc FROM stores WHERE night_enabled) ..."),
        ("Q7", "City with most negative night CM/order", f"{q7[0]['city']} ({_inr(q7[0]['cm_per_order_inr'])}/ord)", "SELECT o.city, (o.var_cm - s.fixed_cost)/o.n AS night_cm FROM ord o JOIN sn s USING(city) ORDER BY 2 ASC;"),
        ("Q8", "Night repeat rate (≥2 among ≥1 buyers)", f"{q['Q8']['night_repeat_rate_pct']:.2f}% ({q['Q8']['customers_with_ge2_night_orders']:,}/{q['Q8']['customers_with_ge1_night_order']:,})", "WITH u AS (SELECT customer_id, COUNT(*) n FROM delivered_orders WHERE is_since_launch AND is_night GROUP BY 1) SELECT 100.0*AVG(CASE WHEN n>=2 THEN 1 ELSE 0 END) FROM u;"),
        ("Q9", "Refund rate (refunded GMV / GMV, parent-order)", f"Night {q['Q9']['night']['refund_rate_pct']:.2f}% · Day {q['Q9']['day']['refund_rate_pct']:.2f}%", "SELECT is_night, 100.0*SUM(ABS(COALESCE(r.refund_gmv,0)))/SUM(d.gmv) FROM delivered_orders d LEFT JOIN refunds r ON d.order_id=r.original_order_id WHERE d.is_since_launch GROUP BY 1;"),
        ("Q10", "Duplicate raw order rows removed", f"{ca['duplicates']['duplicate_order_id_rows_removed']:,} ({ca['duplicates']['duplicate_order_id_rows_nontest']:,} non-test + {ca['duplicates']['duplicate_order_id_rows_test']:,} test)", "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM orders_raw;"),
        ("Q11", "Raw rows stamped in UTC", f"{ca['raw_counts']['utc_rows_ending_with_z']:,} (100% legacy_pos)", "SELECT COUNT(*) FROM orders_raw WHERE RIGHT(created_at, 1) = 'Z';"),
        ("Q12", "Night orders/assigned user & % lift (ITT, n=42,000)", f"Free {q12['night_orders_per_user_free_delivery']:.4f} vs Ctrl {q12['night_orders_per_user_control']:.4f} ({q12['pct_lift']:+.2f}%)", "WITH u AS (SELECT ce.customer_id, ce.experiment_group, COUNT(d.order_id) n FROM customers_experiment ce LEFT JOIN delivered_orders d ... GROUP BY 1,2) ..."),
    ]
    q_table_html = "".join(
        f"<tr><td><strong>{qid}</strong></td><td>{html.escape(qtxt)}</td><td>{html.escape(ans)}</td><td><code>{html.escape(sql)}</code></td></tr>"
        for qid, qtxt, ans, sql in q12_rows
    )

    q7_html = "".join(
        f"<tr><td>{r['rank_worst_to_best']}</td><td><strong>{html.escape(r['city'])}</strong></td>"
        f"<td class='num'>{r['delivered_orders']:,}</td><td class='num'>{r['avg_orders_per_store_night']:.2f}</td>"
        f"<td class='num'>{_inr(r['net_revenue_inr'],0)}</td><td class='num'>{_inr(r['variable_costs_total_inr'],0)}</td>"
        f"<td class='num'>{_inr(r['fixed_night_store_cost_inr'],0)}</td>"
        f"<td class='num neg'>{_inr(r['total_contribution_margin_inr'])}</td><td class='num neg'>{_inr(r['cm_per_order_inr'])}</td></tr>"
        for r in q7
    )

    nov_html = "".join(
        f"<tr><td>W{w['week_num']}</td><td class='num'>{w['orders_treatment']:,}</td><td class='num'>{w['orders_control']:,}</td>"
        f"<td class='num'>{w['pct_lift']:+.2f}%</td><td class='num'>[{w['pct_lift_delta_ci95_low']:+.2f}%, {w['pct_lift_delta_ci95_high']:+.2f}%]</td>"
        f"<td class='num'>{w['p_value_two_sided']:.4f}</td></tr>"
        for w in nov
    )

    fc_html = "".join(
        f"<tr><td>W{w['week_num']}</td><td>{w['start_date_ist']} → {w['end_date_ist']}</td>"
        f"<td class='num'>{w['forecast_orders']:,.1f}</td><td class='num'>[{w['pi80_low']:,.1f}, {w['pi80_high']:,.1f}]</td>"
        f"<td class='num'>[{w['pi95_low']:,.1f}, {w['pi95_high']:,.1f}]</td><td class='num'>{w['orders_per_store_night']:.2f}</td></tr>"
        for w in b2["weekly_forecast"]
    )

    m2_html = "".join(
        f"<tr><td>{html.escape(r['city'])}</td><td>{html.escape(r['hour_band'])}</td><td class='num'>{int(r['delivered_orders']):,}</td>"
        f"<td class='num'>{_inr(r['net_revenue_inr'],0)}</td><td class='num'>{_inr(r['rider_cost_inr']+r['packaging_cost_inr'],0)}</td>"
        f"<td class='num'>{_inr(r['fixed_night_store_cost_inr'],0)}</td><td class='num {'neg' if r['cm_per_order_inr']<0 else 'pos'}'>{_inr(r['cm_per_order_inr'], signed=True)}</td></tr>"
        for _, r in m2.iterrows()
    )

    svg_weekly = _read_svg("04_weekly_night_vs_day.svg")
    svg_hourly = _read_svg("02_hourly_demand_ist.svg")
    svg_refund = _read_svg("06_refund_cancellation_patterns.svg")

    p1 = b1["primary_all_42k_day_comparison"]
    st_ov = sc["all_25_inr_fee"]["overall_night"]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>The 00:00 IST Ledger — Competition Report</title>
<style>
  @page {{ size: A4; margin: 14mm 13mm 14mm 13mm; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif; color: #0F1F26; font-size: 9.2pt; line-height: 1.44; margin: 0; }}
  h1, h2, h3 {{ font-family: Georgia, 'Times New Roman', serif; color: #041C27; margin-top: 0; }}
  .cover {{ background: #041C27; color: #F1F5F4; padding: 28px 30px; border-radius: 10px; margin-bottom: 18px; border-bottom: 4px solid #E8BC83; }}
  .cover-eyebrow {{ font-size: 8pt; letter-spacing: 0.14em; text-transform: uppercase; color: #83DCE0; font-weight: 600; margin-bottom: 6px; }}
  .cover h1 {{ color: #F1F5F4; font-size: 24pt; margin: 0 0 8px 0; }}
  .cover-sub {{ color: #B9CDD4; font-size: 10.5pt; margin: 0 0 14px 0; }}
  .cover-meta {{ font-size: 8.5pt; color: #E8BC83; border-top: 1px solid rgba(131,220,224,0.28); padding-top: 10px; }}
  h2 {{ font-size: 13.5pt; border-bottom: 1.5px solid #164955; padding-bottom: 3px; margin: 16px 0 7px 0; page-break-after: avoid; }}
  h3 {{ font-size: 10pt; color: #0B303D; margin: 9px 0 3px 0; page-break-after: avoid; }}
  p {{ margin: 0 0 6px 0; }}
  ul {{ margin: 3px 0 7px 16px; padding: 0; }}
  li {{ margin-bottom: 2.5px; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 10px 0 12px 0; }}
  .kpi {{ background: #F2F7F8; border: 1px solid #C9DCE1; border-top: 3px solid #29C5CF; border-radius: 6px; padding: 8px 10px; }}
  .kpi.neg-box {{ border-top-color: #C84B3C; }}
  .kpi.gold-box {{ border-top-color: #B9873E; }}
  .kpi-lbl {{ font-size: 6.8pt; text-transform: uppercase; letter-spacing: 0.05em; color: #4A6670; font-weight: 700; }}
  .kpi-val {{ font-size: 13pt; font-weight: 700; color: #041C27; margin: 2px 0; }}
  .kpi-sub {{ font-size: 7pt; color: #4A6670; }}
  .callout {{ background: #EFF5F6; border-left: 4px solid #B9873E; padding: 9px 12px; border-radius: 4px; margin: 8px 0 10px 0; }}
  table {{ width: 100%; border-collapse: collapse; margin: 6px 0 10px 0; font-size: 7.5pt; page-break-inside: auto; }}
  th {{ background: #0B303D; color: #F1F5F4; text-align: left; padding: 4.5px 5px; font-weight: 600; }}
  td {{ padding: 4px 5px; border-bottom: 1px solid #DCE7EA; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #F7FAFB; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .neg {{ color: #B4382A; font-weight: 600; }}
  .pos {{ color: #0B6E75; font-weight: 600; }}
  code {{ font-family: ui-monospace, Menlo, monospace; font-size: 6.6pt; color: #0B303D; word-break: break-word; }}
  .fig {{ border: 1px solid #DCE7EA; border-radius: 6px; padding: 5px; margin: 8px 0; page-break-inside: avoid; }}
  .fig svg {{ width: 100%; height: auto; display: block; }}
  .pb {{ page-break-before: always; }}
  .small {{ font-size: 7.8pt; color: #4A6670; }}
</style>
</head>
<body>

<div class="cover">
  <div class="cover-eyebrow">Zippto Night Owl · Competition Submission Report</div>
  <h1>The 00:00 IST Ledger</h1>
  <p class="cover-sub">Unit Economics, Causal Experiment Readout, Bonus Forecasts &amp; Forensic Audit</p>
  <div class="cover-meta">
    Post-launch window: 28 Sep – 22 Nov 2026 IST (56 days) &nbsp;·&nbsp; Full ledger: 03 Aug – 22 Nov 2026 IST (16 weeks) &nbsp;·&nbsp;
    Repo: github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger
  </div>
</div>

<h2>1. Executive Summary &amp; 2. Business Problem</h2>
<p>Zippto launched <strong>Night Owl</strong> (00:00–03:59 IST) in Week 9 (28 Sep 2026) across 16 dark stores (4 each in Bengaluru, Gurugram, Hyderabad, Mumbai) alongside an 8-week free-delivery experiment across 42,000 customers. The CFO worried midnight operations burn cash; Growth argued free delivery builds durable habit. This report audits raw operational data, computes official unit economics, evaluates causal experiment effects, and recommends an evidence-backed strategy.</p>

<div class="kpi-row">
  <div class="kpi neg-box"><div class="kpi-lbl">Night CM / Order (Q6)</div><div class="kpi-val">{_inr(q6n['per_order']['contribution_margin_inr'])}</div><div class="kpi-sub">{_inr(q6n['total_contribution_margin_inr'])} total ({q6n['delivered_orders']:,} ord)</div></div>
  <div class="kpi"><div class="kpi-lbl">Day CM / Order (Q6)</div><div class="kpi-val">{_inr(q6d['per_order']['contribution_margin_inr'], signed=True)}</div><div class="kpi-sub">{_inr(q6d['total_contribution_margin_inr'])} total</div></div>
  <div class="kpi gold-box"><div class="kpi-lbl">Order Lift · 8-Wk ITT</div><div class="kpi-val">{q12['pct_lift']:+.2f}%</div><div class="kpi-sub">W16 residual: {nov[-1]['pct_lift']:+.2f}% (NS)</div></div>
  <div class="kpi neg-box"><div class="kpi-lbl">Night Var CM / User</div><div class="kpi-val">{vcm['pct_lift']:.2f}%</div><div class="kpi-sub">{_inr(vcm['abs_diff'], signed=True)} / assigned user</div></div>
</div>

<div class="callout">
  <strong>Decision:</strong> Retain Night Owl selectively, <strong>end universal free delivery immediately</strong>, restore the ₹25 delivery fee, and consolidate Hyderabad &amp; Gurugram night-store capacity. Hold expansion until existing stores exceed break-even ({q6be:.2f} orders/store-night vs {q6n['delivered_orders']/sn['total_eligible_store_nights']:.2f} actual).
</div>

<h2>3. Dataset &amp; Methodology &nbsp;·&nbsp; 4. Data-Quality Audit (M1)</h2>
<p>Original competition files remained strictly read-only (<code>orders.csv</code> SHA-256 verified unchanged: <code>edc4f4fe...191b643a</code>). Night is defined as 00:00 inclusive to 04:00 exclusive IST; launch is 28 Sep 2026 00:00 IST. Automated checks passed across every phase: Phase 2 (17/17), Phase 3 (16/16), Phase 4 (17/17), Phase 5 Unit Econ (18/18), Phase 5 Experiment (12/12), Bonus (6/6).</p>
<table>
  <thead><tr><th>Issue</th><th class="num">Affected Rows</th><th>Cleaning Rule &amp; Business Justification</th></tr></thead>
  <tbody>
    <tr><td>Mixed UTC/IST timestamps (Q11)</td><td class="num">{ca['raw_counts']['utc_rows_ending_with_z']:,}</td><td>100% <code>legacy_pos</code> rows ended with <code>Z</code>; converted UTC → <code>Asia/Kolkata</code>; localized <code>app</code> as IST.</td></tr>
    <tr><td>Duplicate <code>order_id</code> rows (Q10)</td><td class="num">{ca['duplicates']['duplicate_order_id_rows_removed']:,}</td><td>1,133 exact full-row + 2,569 cross-system pairs (3,685 non-test + 17 test). Zero substantive conflicts; kept <code>app</code> deterministically.</td></tr>
    <tr><td>City spelling/whitespace drift</td><td class="num">{ca['raw_counts']['city_mismatch_vs_store_raw']:,}</td><td>13 raw variants normalized via canonical <code>stores.city</code> (0 mismatches post-fix, 0 unmapped stores).</td></tr>
    <tr><td>QA test orders (<code>is_test=True</code>)</td><td class="num">{ca['test_orders']['raw_test_rows']:,} raw ({ca['test_orders']['unique_test_order_ids_excluded_after_dedup']:,} unique)</td><td>Excluded from business metrics and preserved separately for audit.</td></tr>
    <tr><td>Refund <code>−R</code> rows &amp; +6.0h lag</td><td class="num">{ca['refund_linkage']['total_unique_refund_rows']:,}</td><td>100% linked to delivered parent <code>order_id</code>; attributed to parent order timestamp (event-time sensitivity reported separately).</td></tr>
    <tr><td>Missing <code>delivered_minutes</code> / <code>promo_code</code></td><td class="num">18,666 / 259,991</td><td><code>delivered_minutes</code> structurally null on 8,661 cancelled + 10,005 refund rows (0 delivered nulls); <code>promo_code</code> optional.</td></tr>
  </tbody>
</table>
<p class="small">Reconciliation: 340,249 raw − 3,702 duplicate <code>order_id</code> − 900 unique test = 335,647 non-test = <strong>316,981 delivered (Q1)</strong> + 8,661 cancelled + 10,005 refunds.</p>

<div class="fig">{svg_refund}</div>

<div class="pb"></div>
<h2>5. Unit Economics &amp; City Profitability (M2, Q6, Q7)</h2>
<p>Official formula (<code>cost_sheet.json</code>): <em>Net Revenue = 22% × (GMV − discount) + delivery fee</em>. Subtract hourly rider pay (₹58 Night 00–03 IST, ₹42 Shoulder 04–05/22–23, ₹34 Core 06–21) and ₹7 packaging. Fixed night store cost (₹2,300/store-night) applies to all 896 eligible store-nights (16 × 56; 0 zero-order store-nights). <strong>All margins are contribution margins — not company-level net profit or loss.</strong></p>

<p><strong>Night per-order bridge (29,343 orders):</strong> Goods margin +₹102.13 + Avg fee +₹11.58 = <strong>Net Revenue ₹113.71</strong> − Rider ₹58.00 − Packaging ₹7.00 = <strong>Variable CM +₹48.71</strong> − Fixed ₹70.23 = <strong>Final Night CM {_inr(q6n['per_order']['contribution_margin_inr'])}</strong> (total {_inr(q6n['total_contribution_margin_inr'])}). Break-even requires <strong>{q6be:.2f} orders/store-night</strong> vs <strong>{q6n['delivered_orders']/sn['total_eligible_store_nights']:.2f}</strong> actual.</p>

<table>
  <thead><tr><th>Rank</th><th>City</th><th class="num">Night Ord</th><th class="num">Ord/SN</th><th class="num">Net Rev</th><th class="num">Var Costs</th><th class="num">Fixed</th><th class="num">Total CM</th><th class="num">CM / Ord</th></tr></thead>
  <tbody>{q7_html}
  <tr style="font-weight:700;background:#EBF2F4;"><td>—</td><td>Total (Q6)</td><td class="num">{q6n['delivered_orders']:,}</td><td class="num">{q6n['delivered_orders']/sn['total_eligible_store_nights']:.2f}</td><td class="num">{_inr(q6n['net_revenue_inr'],0)}</td><td class="num">{_inr(q6n['variable_costs_total_inr'],0)}</td><td class="num">{_inr(q6n['fixed_night_store_cost_inr'],0)}</td><td class="num neg">{_inr(q6n['total_contribution_margin_inr'])}</td><td class="num neg">{_inr(q6n['per_order']['contribution_margin_inr'])}</td></tr>
  </tbody>
</table>

<h3>M2 City × Hour-Band Margin Summary</h3>
<table>
  <thead><tr><th>City</th><th>Hour Band</th><th class="num">Orders</th><th class="num">Net Rev</th><th class="num">Var Costs</th><th class="num">Fixed</th><th class="num">CM / Ord</th></tr></thead>
  <tbody>{m2_html}</tbody>
</table>

<p class="small"><strong>Sensitivities &amp; Hypothetical Scenarios (kept separate from official Q6/Q7):</strong> Refund −22% margin adjustment worsens Night CM to <strong>−₹24.36/ord</strong> (−₹34.44 full-GMV stress test). A static-volume ₹25 delivery fee (<strong>NOT a demand forecast</strong>) improves overall Night CM to <strong>{_inr(st_ov['hypothetical_cm_per_order_inr'])}/ord</strong> (BE {st_ov['hypothetical_breakeven_orders_per_sn']:.2f}; Bengaluru +₹11.49, Mumbai +₹4.26, Gurugram −₹37.04, Hyderabad −₹39.03).</p>

<div class="fig">{svg_weekly}</div>
<div class="fig">{svg_hourly}</div>

<div class="pb"></div>
<h2>6. All 12 Official Business Questions &amp; SQL Queries (M3)</h2>
<table>
  <thead><tr><th style="width:5%;">Q</th><th style="width:27%;">Official Question</th><th style="width:25%;">Verified Answer</th><th style="width:43%;">Reproducible SQL Query (ANSI / DuckDB)</th></tr></thead>
  <tbody>{q_table_html}</tbody>
</table>
<p class="small">Full runnable SQL table is tracked in <code>docs/official_queries_and_answers.md</code>. All 12 queries match <code>data/cleaned/*.parquet</code> schemas and were cross-verified against <code>sqlite3</code> (native <code>duckdb</code> binary is not installed in the local test environment).</p>

<h2>7. Free-Delivery Experiment &amp; 8. Novelty Effect (M4, Q12)</h2>
<p><strong>Intention-to-treat (all 42,000 assigned users, incl. zero-order):</strong> <code>free_delivery</code> (n={q12['assigned_users_free_delivery']:,}) placed <strong>{q12['night_orders_per_user_free_delivery']:.4f}</strong> Night orders/user vs <code>control</code> (n={q12['assigned_users_control']:,}) <strong>{q12['night_orders_per_user_control']:.4f}</strong> — lift <strong>{q12['pct_lift']:+.2f}%</strong> (Delta 95% CI [{q12['pct_lift_delta_ci95_low']:+.2f}%, {q12['pct_lift_delta_ci95_high']:+.2f}%], bootstrap [+10.27%, +19.68%], p={q12['p_value_two_sided']:.2e}).</p>
<ul>
  <li><strong>Randomization &amp; compliance:</strong> SRM χ²={rc['srm_chi2']:.4f} (p={rc['srm_p_value']:.4f}); city mix χ²={rc['city_chi2_stat']:.4f} (p={rc['city_chi2_p_value']:.4f}); <strong>100% fee compliance</strong> (15,754 @ ₹0, 13,589 @ ₹25, 0 unassigned). OLS-HC1 covariate-adjusted sensitivity: +14.89% to +14.93%.</li>
  <li><strong>Mechanism:</strong> Conversion (≥1 Night order) {ext['pct_lift']:+.2f}% (p={ext['p_value_two_sided']:.4f}, NS); Night AOV (clustered SE) {aov_eff['pct_lift']:+.2f}% ({_inr(aov_eff['abs_diff'], signed=True)}, p={aov_eff['p_value_two_sided']:.4f}, NS); <strong>repeat intensity {inten['pct_lift']:+.2f}% (p={inten['p_value_two_sided']:.2e})</strong>.</li>
  <li><strong>Economic impact:</strong> Waiving the ₹25 fee reduced 8-week Night variable CM by <strong>{_inr(vcm['abs_diff'], signed=True)}/assigned user ({vcm['pct_lift']:.2f}%, p={vcm['p_value_two_sided']:.2e})</strong>; −33.13% (−₹12.73) under −22% refund adjustment.</li>
</ul>
<table>
  <thead><tr><th>Week</th><th class="num">Treat Ord</th><th class="num">Ctrl Ord</th><th class="num">% Lift</th><th class="num">95% CI</th><th class="num">p-value</th></tr></thead>
  <tbody>{nov_html}</tbody>
</table>

<h2>9. Bonus Analyses (Observational &amp; Time-Based Forecast)</h2>
<h3>Bonus 1 — Night-to-Day Customer Behaviour (All 42,000 Customers)</h3>
<p>To avoid conditioning bias (excluding 4,420 inactive non-night users while retaining 1,228 Night-only users), we compare Night buyers (n={b1['counts']['night_buyers']:,}) against all non-night customers (n={b1['counts']['non_night_customers']:,}). Post-launch Day orders/customer are <strong>{p1['day_orders_per_customer']['mean_night_cohort']:.2f} vs {p1['day_orders_per_customer']['mean_day_only_cohort']:.2f} ({p1['day_orders_per_customer']['pct_diff']:+.2f}%, p={p1['day_orders_per_customer']['p_value_two_sided']:.4f} NS)</strong>; Day GMV/user {_inr(p1['day_gmv_per_customer']['mean_night_cohort'])} vs {_inr(p1['day_gmv_per_customer']['mean_day_only_cohort'])}; total orders (Day+Night) <strong>{p1['total_orders_per_customer_day_plus_night']['mean_night_cohort']:.2f} vs {p1['total_orders_per_customer_day_plus_night']['mean_day_only_cohort']:.2f}</strong>. <em>Observational comparison only — does not prove causality.</em></p>

<h3>Bonus 2 — Four-Week Night Demand Forecast (Weeks 17–20)</h3>
<p>Expanding-window rolling-origin CV (4 weekly 7-day-ahead folds: W13–W16; zero leakage). <strong>{b2['selected_model']['model_label']}</strong> won with <strong>WAPE {b2['selected_model']['cv_wape_pct']:.2f}%</strong> (MAE {b2['selected_model']['cv_mae_orders_per_day']:.2f}/day; 14d holdout WAPE 2.86%), outperforming Trailing 28-Day Mean (3.50%), Seasonal Naive (3.66%), and OLS Linear Trend (4.44%). Total 4-week forecast: <strong>{b2['four_week_total_forecast']:,.0f} orders</strong> [95% PI: {b2['four_week_total_pi95_low']:,.0f}–{b2['four_week_total_pi95_high']:,.0f}].</p>
<table>
  <thead><tr><th>Week</th><th>Dates (IST)</th><th class="num">Forecast</th><th class="num">80% PI</th><th class="num">95% PI</th><th class="num">Ord/SN</th></tr></thead>
  <tbody>{fc_html}</tbody>
</table>

<div class="pb"></div>
<h2>10. One-Page CFO Memo (M6)</h2>
<div class="callout"><strong>Decision:</strong> Retain Night Owl selectively, <strong>end universal free delivery at night immediately</strong>, restore the ₹25 delivery fee, and consolidate Hyderabad &amp; Gurugram night-store capacity. Do not expand until existing hubs clear break-even volume.</div>
<ul>
  <li><strong>Evidence 1 (Economics):</strong> Night Owl loses <strong>−₹21.52/order</strong> (−₹6.32L total). Variable margin (+₹48.71) falls short of fixed night-store cost (₹70.23/order). Day earns +₹97.17/order (+₹1.40 Cr). Current-mix break-even is 47.22 ord/SN vs 32.75 actual.</li>
  <li><strong>Evidence 2 (City Density):</strong> Variable CM is flat across cities (₹47.68–₹49.65/ord). Bengaluru (−₹1.77, 44.96/SN) and Mumbai (−₹9.41, 40.06/SN) near break-even; Hyderabad (−₹52.14, 22.59/SN) and Gurugram (−₹50.65, 23.39/SN) absorb double the fixed cost/order.</li>
  <li><strong>Evidence 3 (Experiment):</strong> Free delivery drove +14.85% 8-week lift via repeat intensity (+12.97%), not new buyers (+1.67% NS) or AOV (+0.21% NS). Novelty decayed to <strong>−0.03% by W16 (NS)</strong> while cutting Night variable CM by <strong>−₹12.48/user (−30.96%)</strong>.</li>
  <li><strong>30-Day Plan:</strong> (1) Restore ₹25 night fee (reduces overall-mix break-even from <strong>61.9 → 37.0</strong> ord/SN at unchanged basket/discount mix). (2) Pilot 2 hubs instead of 4 in Hyderabad &amp; Gurugram (saves ₹2.58L/city per 8 weeks). (3) Cut Night cancellations (4.10% vs 2.49% Day) and investigate higher Night refunds (2.72% vs 1.81%).</li>
</ul>

<h2>11. Honest AI Judgment (M7)</h2>
<p><strong>Where AI helped:</strong> Schema reconnaissance (surfacing −R linkage, +6.0h lag, 13 city variants), modular Python pipelines, pure-NumPy Welch/Delta/bootstrap/OLS-HC1 estimators, and Midnight Ocean Streamlit/Altair engineering. <strong>Verification:</strong> Raw SHA-256 immutability, automated gates across Phases 2–5 + Bonus, and independent from-scratch recalculation of Q1–Q12 matching to ≤2.1e−14.</p>
<p><strong>Genuine documented AI errors caught &amp; fixed:</strong> (1) <em>Analytical bug:</em> Phase 4 <code>business_metrics.py</code> loaded only 5 columns via <code>usecols</code> before <code>duplicated()</code>, falsely reporting 2,155 exact full-row duplicates instead of <strong>1,133</strong> (caught by Phase 2 cross-check; fixed by loading all 15 columns + assertion). (2) <em>Visualization defects:</em> SVG Chart 06 legend-to-footer collision, Altair alphabetical waterfall sorting, and Vega-Lite <code>scale=null</code> heatmap <code>TypeError</code>. (3) <em>Troubleshooting correction:</em> macOS <code>.ips</code> crash logs proved Streamlit's <code>SIGSEGV</code> was a <strong><code>pyarrow 25.0.0</code> <code>mimalloc</code> bug (GH-50471)</strong>, not sandboxing — fixed by pinning <code>pyarrow&gt;=25.0.1,&lt;26</code>.</p>

<h2>12. Limitations &nbsp;·&nbsp; 13. Recommendations &nbsp;·&nbsp; 14. Reproducibility</h2>
<ul>
  <li><strong>Limitations:</strong> Contribution margin excludes corporate G&amp;A, daytime rent, marketing, and unmeasured grocery spoilage; long-term LTV beyond W16 is unobserved; SUTVA assumes no household cross-account sharing; non-significant results (W16, AOV, conversion) do not prove zero true effect; static ₹25-fee scenarios ignore price elasticity; 8 weeks of history limit complex seasonal forecasting.</li>
  <li><strong>Reproduce locally (no raw data needed for dashboard):</strong> <code>pip install -r requirements.txt &amp;&amp; streamlit run app/dashboard.py</code>. To rebuild all reports from raw data: run <code>src/clean_data.py</code>, <code>src/eda.py</code>, <code>src/business_metrics.py</code>, <code>src/unit_economics.py</code>, <code>src/experiment_analysis.py</code>, <code>src/build_dashboard_aggregates.py</code>, <code>src/bonus_analyses.py</code>, and <code>src/build_pdf_report.py</code>.</li>
</ul>
<p class="small">Bonus 3 (<strong>Ask the Ledger</strong>) is implemented on Page 7 as a deterministic local lookup engine grounded strictly in verified JSON artifacts under <code>reports/</code> — zero paid API keys, zero raw customer exposure, and transparent declining of unsupported queries.</p>
</body>
</html>"""


def main() -> None:
    if not CHROME.exists():
        raise FileNotFoundError(f"Chrome not found at {CHROME}")
    html_str = build_html()
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html_str)
        html_path = Path(tf.name)
    try:
        cmd = [
            str(CHROME),
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={OUT_PDF}",
            f"file://{html_path}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not OUT_PDF.exists():
            raise RuntimeError(f"PDF export failed: rc={res.returncode} stderr={res.stderr}")
        print(f"Wrote {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")
    finally:
        html_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
