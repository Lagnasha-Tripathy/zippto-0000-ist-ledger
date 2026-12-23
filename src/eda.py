"""Phase 3: Reproducible Exploratory Data Analysis (EDA) Pipeline.

Project: The 00:00 IST Ledger (Zippto Night Owl)
Reads cleaned Parquet outputs from data/cleaned/ (produced by Phase 2 src/clean_data.py),
computes exploratory diagnostics across sections A-G, validates reconciliation against
Phase 2 audit counts, and generates vector SVG visualizations under reports/figures/.

Important scope guardrails:
- Does NOT modify raw datasets or Phase 2 cleaning logic.
- Does NOT finalize the 12 official competition answers.
- Does NOT calculate final contribution margins / unit economics.
- Does NOT calculate causal experiment lift or treatment-effect conclusions.
"""

from __future__ import annotations

import html
import json
import math
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = REPO_ROOT / "data" / "cleaned"
FIG_DIR = REPO_ROOT / "reports" / "figures"
METRICS_PATH = REPO_ROOT / "reports" / "eda_metrics.json"

IST_TZ = "Asia/Kolkata"
LAUNCH_DATE_STR = "2026-09-28"
LAUNCH_DATE = pd.Timestamp(LAUNCH_DATE_STR).date()

# Accessible, colorblind-safe corporate palette
NAVY = "#1E3A5F"
INDIGO = "#4F46E5"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#DC2626"
SLATE = "#64748B"
LIGHT_GRAY = "#E2E8F0"
BG_SOFT = "#F8FAFC"
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#475569"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def svg_header(width: int, height: int, title: str, subtitle: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#FFFFFF" stroke="{LIGHT_GRAY}" stroke-width="1"/>',
        f'<text x="36" y="34" font-family="{FONT}" font-size="18" font-weight="700" fill="{TEXT_DARK}">{esc(title)}</text>',
        f'<text x="36" y="54" font-family="{FONT}" font-size="12" fill="{TEXT_MUTED}">{esc(subtitle)}</text>',
    ]


def svg_footer(width: int, height: int, note: str) -> list[str]:
    return [
        f'<text x="36" y="{height - 14}" font-family="{FONT}" font-size="10.5" fill="{SLATE}">{esc(note)}</text>',
        "</svg>",
    ]


def nice_max(val: float, pad: float = 1.12) -> float:
    if val <= 0:
        return 1.0
    raw = val * pad
    mag = 10 ** math.floor(math.log10(raw))
    for mult in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if mult * mag >= raw:
            return float(mult * mag)
    return float(10 * mag)


def fmt_int(x: float | int) -> str:
    return f"{int(round(x)):,}"


def write_and_validate_svg(path: Path, lines: list[str]) -> None:
    content = "\n".join(lines) + "\n"
    path.write_text(content, encoding="utf-8")
    ET.parse(path)  # Verify well-formed XML


# ---------------------------------------------------------------------------
# Chart Generators (zero-dependency vector SVG)
# ---------------------------------------------------------------------------

def plot_daily_order_trend(daily: pd.DataFrame, path: Path) -> dict[str, int]:
    w, h = 980, 420
    ml, mr, mt, mb = 72, 34, 86, 68
    pw, ph = w - ml - mr, h - mt - mb

    n = len(daily)
    ymax = nice_max(float(daily["total"].max()), pad=1.10)
    yticks = 5

    def sx(i: int) -> float:
        return ml + (i / max(n - 1, 1)) * pw

    def sy(v: float) -> float:
        return mt + ph - (v / ymax) * ph

    lines = svg_header(
        w,
        h,
        "Daily Delivered Order Volume (IST, 16 Weeks)",
        "Daytime (06:00-23:59 IST) vs Night Owl (00:00-03:59 IST) delivered orders, 2026-08-03 to 2026-11-22",
    )

    # Shade post-launch region
    launch_idx = int(daily.index[daily["order_date_ist"] == LAUNCH_DATE][0])
    lx = sx(launch_idx)
    lines.append(f'<rect x="{lx:.1f}" y="{mt}" width="{ml + pw - lx:.1f}" height="{ph}" fill="#EEF2FF" opacity="0.65"/>')

    # Y gridlines & labels
    for k in range(yticks + 1):
        val = (ymax / yticks) * k
        y = sy(val)
        lines.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml + pw}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ml - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{TEXT_MUTED}">{fmt_int(val)}</text>')

    # Launch line
    lines.append(f'<line x1="{lx:.1f}" y1="{mt - 6}" x2="{lx:.1f}" y2="{mt + ph}" stroke="{INDIGO}" stroke-width="1.5" stroke-dasharray="5,4"/>')
    lines.append(f'<text x="{lx + 6:.1f}" y="{mt + 13}" font-family="{FONT}" font-size="11" font-weight="600" fill="{INDIGO}">Night Owl Launch (28 Sep 2026)</text>')

    # Polyline series: total, day, night
    series = [
        ("total", NAVY, 2.2, "Total Delivered"),
        ("day", TEAL, 1.8, "Day (06:00-23:59 IST)"),
        ("night", INDIGO, 2.0, "Night (00:00-03:59 IST)"),
    ]
    for col, color, sw, _ in series:
        pts = " ".join(f"{sx(i):.1f},{sy(float(v)):.1f}" for i, v in enumerate(daily[col]))
        lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="{sw}" points="{pts}"/>')

    # X-axis ticks every 14 days + final day
    tick_idxs = sorted(set(list(range(0, n, 14)) + [launch_idx, n - 1]))
    for i in tick_idxs:
        x = sx(i)
        dt_lbl = pd.Timestamp(daily.iloc[i]["order_date_ist"]).strftime("%b %d")
        lines.append(f'<line x1="{x:.1f}" y1="{mt + ph}" x2="{x:.1f}" y2="{mt + ph + 5}" stroke="{SLATE}" stroke-width="1"/>')
        lines.append(f'<text x="{x:.1f}" y="{mt + ph + 20}" text-anchor="middle" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">{dt_lbl}</text>')

    # Axes
    lines.append(f'<line x1="{ml}" y1="{mt + ph}" x2="{ml + pw}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')

    # Legend
    leg_x = ml
    for col, color, sw, label in series:
        lines.append(f'<line x1="{leg_x}" y1="74" x2="{leg_x + 20}" y2="74" stroke="{color}" stroke-width="{sw + 0.6}"/>')
        lines.append(f'<text x="{leg_x + 26}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">{esc(label)}</text>')
        leg_x += 185

    # Y-axis title
    lines.append(f'<text x="18" y="{mt + ph / 2:.1f}" transform="rotate(-90 18 {mt + ph / 2:.1f})" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_MUTED}">Delivered Orders / Day</text>')

    lines.extend(svg_footer(w, h, "Source: Zippto Night Owl v1.1 cleaned delivered_orders.parquet (n = 316,981; excludes duplicates, test orders, cancelled & refund rows)."))
    write_and_validate_svg(path, lines)
    return {"series_total_sum": int(daily["total"].sum()), "series_day_sum": int(daily["day"].sum()), "series_night_sum": int(daily["night"].sum())}


def plot_hourly_demand(hourly_post: pd.DataFrame, path: Path) -> dict[str, int]:
    w, h = 960, 420
    ml, mr, mt, mb = 72, 30, 86, 68
    pw, ph = w - ml - mr, h - mt - mb

    full_hours = pd.DataFrame({"order_hour_ist": list(range(24))}).merge(
        hourly_post, on="order_hour_ist", how="left"
    ).fillna({"post_orders": 0})
    ymax = nice_max(float(full_hours["post_orders"].max()), pad=1.15)
    bw = pw / 24.0

    lines = svg_header(
        w,
        h,
        "Hourly Delivered Order Demand — Post-Launch (IST)",
        "24-hour profile since launch (2026-09-28 to 2026-11-22 IST, 56 days); hours 04:00-05:59 have zero orders",
    )

    # Highlight night band (0-3) and closed gap (4-5)
    lines.append(f'<rect x="{ml:.1f}" y="{mt}" width="{bw * 4:.1f}" height="{ph}" fill="#EEF2FF" opacity="0.8"/>')
    lines.append(f'<rect x="{ml + bw * 4:.1f}" y="{mt}" width="{bw * 2:.1f}" height="{ph}" fill="#F1F5F9" opacity="0.9"/>')

    for k in range(6):
        val = (ymax / 5) * k
        y = mt + ph - (val / ymax) * ph
        lines.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml + pw}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ml - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{TEXT_MUTED}">{fmt_int(val)}</text>')

    for i, row in full_hours.iterrows():
        hr = int(row["order_hour_ist"])
        cnt = int(row["post_orders"])
        x = ml + i * bw + bw * 0.14
        bar_w = bw * 0.72
        bar_h = (cnt / ymax) * ph
        y = mt + ph - bar_h
        color = INDIGO if hr < 4 else (SLATE if hr in (4, 5) else TEAL)
        if cnt > 0:
            lines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="2" fill="{color}"/>')
            if hr in (0, 1, 2, 3, 12, 19, 20):
                lines.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" font-family="{FONT}" font-size="9" fill="{TEXT_DARK}">{fmt_int(cnt)}</text>')
        lines.append(f'<text x="{ml + (i + 0.5) * bw:.1f}" y="{mt + ph + 18}" text-anchor="middle" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">{hr:02d}</text>')

    # Region labels
    lines.append(f'<text x="{ml + bw * 2:.1f}" y="{mt + 16}" text-anchor="middle" font-family="{FONT}" font-size="10.5" font-weight="600" fill="{INDIGO}">Night Owl</text>')
    lines.append(f'<text x="{ml + bw * 5:.1f}" y="{mt + ph / 2:.1f}" text-anchor="middle" font-family="{FONT}" font-size="9.5" fill="{SLATE}" transform="rotate(-90 {ml + bw * 5:.1f} {mt + ph / 2:.1f})">No orders (04-05h)</text>')

    lines.append(f'<line x1="{ml}" y1="{mt + ph}" x2="{ml + pw}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')

    # Legend
    lines.append(f'<rect x="{ml}" y="68" width="12" height="12" rx="2" fill="{INDIGO}"/>')
    lines.append(f'<text x="{ml + 18}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Night (00:00-03:59 IST)</text>')
    lines.append(f'<rect x="{ml + 185}" y="68" width="12" height="12" rx="2" fill="{TEAL}"/>')
    lines.append(f'<text x="{ml + 203}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Day (06:00-23:59 IST)</text>')
    lines.append(f'<text x="{ml + pw / 2:.1f}" y="{h - 34}" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_MUTED}">Hour of Day (IST)</text>')
    lines.append(f'<text x="18" y="{mt + ph / 2:.1f}" transform="rotate(-90 18 {mt + ph / 2:.1f})" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_MUTED}">Delivered Orders (56 Days)</text>')

    lines.extend(svg_footer(w, h, "Source: Zippto Night Owl v1.1 cleaned delivered_orders.parquet (post-launch n = 173,726)."))
    write_and_validate_svg(path, lines)
    return {"series_post_sum": int(full_hours["post_orders"].sum())}


def plot_city_order_volume(city_post: pd.DataFrame, path: Path) -> dict[str, int]:
    w, h = 860, 410
    ml, mr, mt, mb = 78, 36, 86, 68
    pw, ph = w - ml - mr, h - mt - mb

    df = city_post.sort_values("total", ascending=False).reset_index(drop=True)
    ymax = nice_max(float(df["total"].max()), pad=1.18)
    slot = pw / len(df)

    lines = svg_header(
        w,
        h,
        "City-Wise Delivered Order Volume — Post-Launch (IST)",
        "Stacked Day vs Night Owl delivered orders (2026-09-28 to 2026-11-22; 7 stores per city: 4 night-enabled, 3 day-only)",
    )

    for k in range(6):
        val = (ymax / 5) * k
        y = mt + ph - (val / ymax) * ph
        lines.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml + pw}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ml - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{TEXT_MUTED}">{fmt_int(val)}</text>')

    for i, row in df.iterrows():
        cx = ml + (i + 0.5) * slot
        bar_w = slot * 0.54
        x = cx - bar_w / 2
        day_h = (row["day"] / ymax) * ph
        night_h = (row["night"] / ymax) * ph
        y_day = mt + ph - day_h
        y_night = y_day - night_h
        lines.append(f'<rect x="{x:.1f}" y="{y_day:.1f}" width="{bar_w:.1f}" height="{day_h:.1f}" fill="{TEAL}"/>')
        lines.append(f'<rect x="{x:.1f}" y="{y_night:.1f}" width="{bar_w:.1f}" height="{night_h:.1f}" fill="{INDIGO}"/>')
        lines.append(f'<text x="{cx:.1f}" y="{y_night - 8:.1f}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="700" fill="{TEXT_DARK}">{fmt_int(row["total"])}</text>')
        lines.append(f'<text x="{cx:.1f}" y="{y_night + night_h / 2 + 4:.1f}" text-anchor="middle" font-family="{FONT}" font-size="10" font-weight="600" fill="#FFFFFF">{fmt_int(row["night"])}</text>')
        lines.append(f'<text x="{cx:.1f}" y="{y_day + day_h / 2 + 4:.1f}" text-anchor="middle" font-family="{FONT}" font-size="10.5" font-weight="600" fill="#FFFFFF">{fmt_int(row["day"])}</text>')
        lines.append(f'<text x="{cx:.1f}" y="{mt + ph + 20}" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="600" fill="{TEXT_DARK}">{esc(row["city"])}</text>')

    lines.append(f'<line x1="{ml}" y1="{mt + ph}" x2="{ml + pw}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')

    lines.append(f'<rect x="{ml}" y="68" width="12" height="12" rx="2" fill="{TEAL}"/>')
    lines.append(f'<text x="{ml + 18}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Day Delivered Orders</text>')
    lines.append(f'<rect x="{ml + 175}" y="68" width="12" height="12" rx="2" fill="{INDIGO}"/>')
    lines.append(f'<text x="{ml + 193}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Night Owl Delivered Orders (00:00-03:59 IST)</text>')
    lines.append(f'<text x="18" y="{mt + ph / 2:.1f}" transform="rotate(-90 18 {mt + ph / 2:.1f})" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_MUTED}">Delivered Orders</text>')

    lines.extend(svg_footer(w, h, "Source: Zippto Night Owl v1.1 cleaned delivered_orders.parquet (post-launch n = 173,726). Exploratory volume only (not Q2 net GMV)."))
    write_and_validate_svg(path, lines)
    return {"series_total_sum": int(df["total"].sum()), "series_night_sum": int(df["night"].sum())}


def plot_weekly_night_vs_day(weekly: pd.DataFrame, path: Path) -> dict[str, int]:
    w, h = 960, 420
    ml, mr, mt, mb = 72, 34, 86, 72
    pw, ph = w - ml - mr, h - mt - mb

    ymax = nice_max(float(weekly["total"].max()), pad=1.15)
    slot = pw / len(weekly)

    lines = svg_header(
        w,
        h,
        "Weekly Delivered Orders: Night Owl vs Daytime (Weeks 1-16)",
        "Weeks 1-8 (pre-launch, day only) vs Weeks 9-16 (post-launch, Night Owl active); note Night dip after Week 9",
    )

    # Shade post-launch
    x_w9 = ml + 8 * slot
    lines.append(f'<rect x="{x_w9:.1f}" y="{mt}" width="{slot * 8:.1f}" height="{ph}" fill="#EEF2FF" opacity="0.65"/>')

    for k in range(6):
        val = (ymax / 5) * k
        y = mt + ph - (val / ymax) * ph
        lines.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml + pw}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ml - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{TEXT_MUTED}">{fmt_int(val)}</text>')

    lines.append(f'<line x1="{x_w9:.1f}" y1="{mt - 6}" x2="{x_w9:.1f}" y2="{mt + ph}" stroke="{INDIGO}" stroke-width="1.5" stroke-dasharray="5,4"/>')
    lines.append(f'<text x="{x_w9 + 6:.1f}" y="{mt + 13}" font-family="{FONT}" font-size="10.5" font-weight="600" fill="{INDIGO}">Post-Launch (W9+)</text>')

    for i, row in weekly.iterrows():
        cx = ml + (i + 0.5) * slot
        bar_w = slot * 0.66
        x = cx - bar_w / 2
        day_h = (row["day"] / ymax) * ph
        night_h = (row["night"] / ymax) * ph
        y_day = mt + ph - day_h
        y_night = y_day - night_h
        lines.append(f'<rect x="{x:.1f}" y="{y_day:.1f}" width="{bar_w:.1f}" height="{day_h:.1f}" fill="{TEAL}"/>')
        if row["night"] > 0:
            lines.append(f'<rect x="{x:.1f}" y="{y_night:.1f}" width="{bar_w:.1f}" height="{night_h:.1f}" fill="{INDIGO}"/>')
            lines.append(f'<text x="{cx:.1f}" y="{y_night - 5:.1f}" text-anchor="middle" font-family="{FONT}" font-size="8.8" font-weight="600" fill="{INDIGO}">{fmt_int(row["night"])}</text>')
        lines.append(f'<text x="{cx:.1f}" y="{mt + ph + 17}" text-anchor="middle" font-family="{FONT}" font-size="10.5" fill="{TEXT_DARK}">W{int(row["week_num"])}</text>')
        dt_lbl = pd.Timestamp(row["week_start"]).strftime("%b %d")
        lines.append(f'<text x="{cx:.1f}" y="{mt + ph + 31}" text-anchor="middle" font-family="{FONT}" font-size="8.8" fill="{SLATE}">{dt_lbl}</text>')

    lines.append(f'<line x1="{ml}" y1="{mt + ph}" x2="{ml + pw}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')

    lines.append(f'<rect x="{ml}" y="68" width="12" height="12" rx="2" fill="{TEAL}"/>')
    lines.append(f'<text x="{ml + 18}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Day Orders</text>')
    lines.append(f'<rect x="{ml + 115}" y="68" width="12" height="12" rx="2" fill="{INDIGO}"/>')
    lines.append(f'<text x="{ml + 133}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Night Owl Orders (labels above post-launch bars show Night count)</text>')
    lines.append(f'<text x="18" y="{mt + ph / 2:.1f}" transform="rotate(-90 18 {mt + ph / 2:.1f})" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_MUTED}">Delivered Orders / Week</text>')

    lines.extend(svg_footer(w, h, "Source: Zippto Night Owl v1.1 cleaned delivered_orders.parquet (16 full weeks Mon-Sun, 2026-08-03 to 2026-11-22 IST)."))
    write_and_validate_svg(path, lines)
    return {"series_total_sum": int(weekly["total"].sum()), "series_night_sum": int(weekly["night"].sum())}


def plot_gmv_distribution(post_day_gmv: pd.Series, post_night_gmv: pd.Series, path: Path) -> dict[str, int]:
    w, h = 940, 420
    ml, mr, mt, mb = 72, 34, 86, 68
    pw, ph = w - ml - mr, h - mt - mb

    bin_edges = np.arange(0, 2050, 50)
    day_hist, _ = np.histogram(post_day_gmv.clip(upper=1999.99), bins=bin_edges)
    night_hist, _ = np.histogram(post_night_gmv.clip(upper=1999.99), bins=bin_edges)
    # Normalize to % of orders within each band so shapes are directly comparable
    day_pct = day_hist / len(post_day_gmv) * 100.0
    night_pct = night_hist / len(post_night_gmv) * 100.0
    ymax = nice_max(float(max(day_pct.max(), night_pct.max())), pad=1.15)

    day_tail = int((post_day_gmv >= 2000).sum())
    night_tail = int((post_night_gmv >= 2000).sum())
    bw = pw / len(day_hist)

    def sx(val: float) -> float:
        return ml + (val / 2000.0) * pw

    def sy(val: float) -> float:
        return mt + ph - (val / ymax) * ph

    lines = svg_header(
        w,
        h,
        "Order Value (GMV) Distribution — Post-Launch Day vs Night Owl",
        "Normalized share (% of orders per ₹50 bin, clipped at ₹2,000+ tail bin); dashed lines mark medians",
    )

    for k in range(6):
        val = (ymax / 5) * k
        y = sy(val)
        lines.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml + pw}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ml - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{TEXT_MUTED}">{val:.1f}%</text>')

    # Semi-transparent bars for Day & Night
    for i in range(len(day_hist)):
        x = ml + i * bw
        yd = sy(float(day_pct[i]))
        yn = sy(float(night_pct[i]))
        lines.append(f'<rect x="{x:.1f}" y="{yd:.1f}" width="{bw:.1f}" height="{mt + ph - yd:.1f}" fill="{TEAL}" opacity="0.45"/>')
        lines.append(f'<rect x="{x:.1f}" y="{yn:.1f}" width="{bw:.1f}" height="{mt + ph - yn:.1f}" fill="{INDIGO}" opacity="0.50"/>')

    # Medians
    med_d = float(post_day_gmv.median())
    med_n = float(post_night_gmv.median())
    for val, color, lbl, y_off in [
        (med_n, INDIGO, f"Night median: ₹{med_n:,.0f}", 14),
        (med_d, TEAL, f"Day median: ₹{med_d:,.0f}", 32),
    ]:
        xm = sx(val)
        lines.append(f'<line x1="{xm:.1f}" y1="{mt}" x2="{xm:.1f}" y2="{mt + ph}" stroke="{color}" stroke-width="2" stroke-dasharray="5,3"/>')
        lines.append(f'<text x="{xm + 6:.1f}" y="{mt + y_off}" font-family="{FONT}" font-size="11" font-weight="600" fill="{color}">{esc(lbl)}</text>')

    for tick in range(0, 2001, 250):
        xt = sx(tick)
        lbl = f"₹{tick:,}+" if tick == 2000 else f"₹{tick:,}"
        lines.append(f'<line x1="{xt:.1f}" y1="{mt + ph}" x2="{xt:.1f}" y2="{mt + ph + 5}" stroke="{SLATE}" stroke-width="1"/>')
        lines.append(f'<text x="{xt:.1f}" y="{mt + ph + 20}" text-anchor="middle" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">{lbl}</text>')

    lines.append(f'<line x1="{ml}" y1="{mt + ph}" x2="{ml + pw}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="{SLATE}" stroke-width="1.2"/>')

    lines.append(f'<rect x="{ml}" y="68" width="12" height="12" rx="2" fill="{TEAL}" opacity="0.6"/>')
    lines.append(f'<text x="{ml + 18}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Post-launch Day (n={fmt_int(len(post_day_gmv))}; ₹2,000+ tail: {fmt_int(day_tail)})</text>')
    lines.append(f'<rect x="{ml + 340}" y="68" width="12" height="12" rx="2" fill="{INDIGO}" opacity="0.65"/>')
    lines.append(f'<text x="{ml + 358}" y="78" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">Post-launch Night (n={fmt_int(len(post_night_gmv))}; ₹2,000+ tail: {fmt_int(night_tail)})</text>')
    lines.append(f'<text x="{ml + pw / 2:.1f}" y="{h - 34}" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_MUTED}">Order GMV (INR, ₹50 bins)</text>')
    lines.append(f'<text x="18" y="{mt + ph / 2:.1f}" transform="rotate(-90 18 {mt + ph / 2:.1f})" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_MUTED}">Share of Orders (%)</text>')

    lines.extend(svg_footer(w, h, "Source: Zippto Night Owl v1.1 cleaned delivered_orders.parquet. Exploratory distribution only; outliers retained without trimming."))
    write_and_validate_svg(path, lines)
    return {"day_n": int(day_hist.sum()), "night_n": int(night_hist.sum())}


def plot_refund_and_cancel_patterns(
    cancel_rates: pd.DataFrame,
    refund_by_hour: pd.DataFrame,
    path: Path,
) -> dict[str, int]:
    w, h = 1020, 470
    lines = svg_header(
        w,
        h,
        "Operational Patterns: Cancellations & Refund Timestamp Shift",
        "Left: Cancellation % of order attempts (delivered + cancelled). Right: Refund counts by IST hour — original order vs +6h refund event.",
    )

    # Panel A (Left): Cancellation % by segment
    ax1_l, ax1_t, ax1_w, ax1_h = 72, 102, 340, 260
    ymax1 = nice_max(float(cancel_rates["cancel_pct"].max()), pad=1.25)
    for k in range(6):
        val = (ymax1 / 5) * k
        y = ax1_t + ax1_h - (val / ymax1) * ax1_h
        lines.append(f'<line x1="{ax1_l}" y1="{y:.1f}" x2="{ax1_l + ax1_w}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ax1_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">{val:.1f}%</text>')

    lines.append(f'<text x="{ax1_l + ax1_w / 2:.1f}" y="{ax1_t - 12}" text-anchor="middle" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{TEXT_DARK}">Cancellation % of Attempts</text>')
    slot1 = ax1_w / len(cancel_rates)
    colors1 = [SLATE, TEAL, INDIGO]
    for i, row in cancel_rates.iterrows():
        cx = ax1_l + (i + 0.5) * slot1
        bw = slot1 * 0.54
        bh = (row["cancel_pct"] / ymax1) * ax1_h
        y = ax1_t + ax1_h - bh
        lines.append(f'<rect x="{cx - bw / 2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{colors1[i % len(colors1)]}"/>')
        lines.append(f'<text x="{cx:.1f}" y="{y - 7:.1f}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="{TEXT_DARK}">{row["cancel_pct"]:.2f}%</text>')
        lines.append(f'<text x="{cx:.1f}" y="{ax1_t + ax1_h + 16}" text-anchor="middle" font-family="{FONT}" font-size="10" fill="{TEXT_DARK}">{esc(row["label_top"])}</text>')
        lines.append(f'<text x="{cx:.1f}" y="{ax1_t + ax1_h + 30}" text-anchor="middle" font-family="{FONT}" font-size="9.5" fill="{SLATE}">{esc(row["label_bot"])}</text>')

    lines.append(f'<line x1="{ax1_l}" y1="{ax1_t + ax1_h}" x2="{ax1_l + ax1_w}" y2="{ax1_t + ax1_h}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ax1_l}" y1="{ax1_t}" x2="{ax1_l}" y2="{ax1_t + ax1_h}" stroke="{SLATE}" stroke-width="1.2"/>')

    # Panel B (Right): Refund counts by IST hour (order_hour_ist vs refund_hour_ist)
    ax2_l, ax2_t, ax2_w, ax2_h = 488, 102, 500, 260
    ymax2 = nice_max(float(max(refund_by_hour["order_hour_count"].max(), refund_by_hour["event_hour_count"].max())), pad=1.18)
    bw2 = ax2_w / 24.0
    lines.append(f'<rect x="{ax2_l}" y="{ax2_t}" width="{bw2 * 4:.1f}" height="{ax2_h}" fill="#EEF2FF" opacity="0.8"/>')

    for k in range(6):
        val = (ymax2 / 5) * k
        y = ax2_t + ax2_h - (val / ymax2) * ax2_h
        lines.append(f'<line x1="{ax2_l}" y1="{y:.1f}" x2="{ax2_l + ax2_w}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ax2_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">{fmt_int(val)}</text>')

    lines.append(f'<text x="{ax2_l + ax2_w / 2:.1f}" y="{ax2_t - 12}" text-anchor="middle" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{TEXT_DARK}">Refunds by IST Hour (All 16 Weeks): Order Time vs +6h Event Time</text>')
    lines.append(f'<text x="{ax2_l + bw2 * 2:.1f}" y="{ax2_t + 14}" text-anchor="middle" font-family="{FONT}" font-size="9.5" font-weight="600" fill="{INDIGO}">Night</text>')

    pts_ord = " ".join(
        f"{ax2_l + (i + 0.5) * bw2:.1f},{ax2_t + ax2_h - (v / ymax2) * ax2_h:.1f}"
        for i, v in enumerate(refund_by_hour["order_hour_count"])
    )
    pts_evt = " ".join(
        f"{ax2_l + (i + 0.5) * bw2:.1f},{ax2_t + ax2_h - (v / ymax2) * ax2_h:.1f}"
        for i, v in enumerate(refund_by_hour["event_hour_count"])
    )
    lines.append(f'<polyline fill="none" stroke="{NAVY}" stroke-width="2.2" points="{pts_ord}"/>')
    lines.append(f'<polyline fill="none" stroke="{CORAL}" stroke-width="2.0" stroke-dasharray="5,3" points="{pts_evt}"/>')

    for i in range(0, 24, 2):
        x = ax2_l + (i + 0.5) * bw2
        lines.append(f'<text x="{x:.1f}" y="{ax2_t + ax2_h + 17}" text-anchor="middle" font-family="{FONT}" font-size="9.5" fill="{TEXT_MUTED}">{i:02d}</text>')
    lines.append(f'<text x="{ax2_l + ax2_w / 2:.1f}" y="{ax2_t + ax2_h + 33}" text-anchor="middle" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">Hour of Day (IST)</text>')

    lines.append(f'<line x1="{ax2_l}" y1="{ax2_t + ax2_h}" x2="{ax2_l + ax2_w}" y2="{ax2_t + ax2_h}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ax2_l}" y1="{ax2_t}" x2="{ax2_l}" y2="{ax2_t + ax2_h}" stroke="{SLATE}" stroke-width="1.2"/>')

    # Legend under Panel B (generous vertical clearance above footer)
    lines.append(f'<line x1="{ax2_l + 20}" y1="{ax2_t + ax2_h + 52}" x2="{ax2_l + 44}" y2="{ax2_t + ax2_h + 52}" stroke="{NAVY}" stroke-width="2.2"/>')
    lines.append(f'<text x="{ax2_l + 50}" y="{ax2_t + ax2_h + 56}" font-family="{FONT}" font-size="10.5" fill="{TEXT_DARK}">Original Order Hour (used in Phase 2)</text>')
    lines.append(f'<line x1="{ax2_l + 276}" y1="{ax2_t + ax2_h + 52}" x2="{ax2_l + 300}" y2="{ax2_t + ax2_h + 52}" stroke="{CORAL}" stroke-width="2.0" stroke-dasharray="5,3"/>')
    lines.append(f'<text x="{ax2_l + 306}" y="{ax2_t + ax2_h + 56}" font-family="{FONT}" font-size="10.5" fill="{TEXT_DARK}">Refund Event Hour (+6.0h lag)</text>')

    lines.extend(svg_footer(w, h, "Source: Zippto Night Owl v1.1 cleaned delivered_orders, cancelled_orders, and refunds Parquet files. Exploratory diagnostics only (not finalized Q9)."))
    write_and_validate_svg(path, lines)
    return {
        "total_cancels": int(cancel_rates["cancels"].sum()),
        "refund_order_hour_sum": int(refund_by_hour["order_hour_count"].sum()),
        "refund_event_hour_sum": int(refund_by_hour["event_hour_count"].sum()),
    }


def plot_experiment_overview(
    group_counts: dict[str, int],
    city_balance_pct: pd.DataFrame,
    srm_p: float,
    path: Path,
) -> dict[str, int]:
    w, h = 960, 440
    lines = svg_header(
        w,
        h,
        "Experiment Randomization & Balance Exploration (Assigned Users)",
        f"All 42,000 assigned customers retained (assigned 2026-09-28). SRM check chi-square p = {srm_p:.4f}. No causal lift calculated in Phase 3.",
    )

    # Panel A (Left): Assigned user counts
    ax1_l, ax1_t, ax1_w, ax1_h = 78, 102, 290, 236
    vals = [group_counts["control"], group_counts["free_delivery"]]
    labels = ["control", "free_delivery"]
    colors = [SLATE, INDIGO]
    ymax1 = nice_max(float(max(vals)), pad=1.22)
    for k in range(5):
        val = (ymax1 / 4) * k
        y = ax1_t + ax1_h - (val / ymax1) * ax1_h
        lines.append(f'<line x1="{ax1_l}" y1="{y:.1f}" x2="{ax1_l + ax1_w}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ax1_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">{fmt_int(val)}</text>')

    lines.append(f'<text x="{ax1_l + ax1_w / 2:.1f}" y="{ax1_t - 12}" text-anchor="middle" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{TEXT_DARK}">Assigned Customers by Group</text>')
    # 50/50 reference line
    y_half = ax1_t + ax1_h - (21000 / ymax1) * ax1_h
    lines.append(f'<line x1="{ax1_l}" y1="{y_half:.1f}" x2="{ax1_l + ax1_w}" y2="{y_half:.1f}" stroke="{AMBER}" stroke-width="1.3" stroke-dasharray="4,3"/>')
    lines.append(f'<text x="{ax1_l + ax1_w - 2}" y="{y_half - 5:.1f}" text-anchor="end" font-family="{FONT}" font-size="9.5" fill="{AMBER}">50% target (21,000)</text>')

    slot1 = ax1_w / 2
    for i, (lbl, val, col) in enumerate(zip(labels, vals, colors)):
        cx = ax1_l + (i + 0.5) * slot1
        bw = slot1 * 0.52
        bh = (val / ymax1) * ax1_h
        y = ax1_t + ax1_h - bh
        lines.append(f'<rect x="{cx - bw / 2:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{col}"/>')
        lines.append(f'<text x="{cx:.1f}" y="{y - 8:.1f}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="700" fill="{TEXT_DARK}">{fmt_int(val)}</text>')
        lines.append(f'<text x="{cx:.1f}" y="{y + 18:.1f}" text-anchor="middle" font-family="{FONT}" font-size="10.5" font-weight="600" fill="#FFFFFF">{val / 42000 * 100:.2f}%</text>')
        lines.append(f'<text x="{cx:.1f}" y="{ax1_t + ax1_h + 20}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="600" fill="{TEXT_DARK}">{esc(lbl)}</text>')

    lines.append(f'<line x1="{ax1_l}" y1="{ax1_t + ax1_h}" x2="{ax1_l + ax1_w}" y2="{ax1_t + ax1_h}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ax1_l}" y1="{ax1_t}" x2="{ax1_l}" y2="{ax1_t + ax1_h}" stroke="{SLATE}" stroke-width="1.2"/>')

    # Panel B (Right): City mix balance (%)
    ax2_l, ax2_t, ax2_w, ax2_h = 445, 102, 480, 236
    cities = list(city_balance_pct.columns)
    ymax2 = 40.0
    for k in range(5):
        val = (ymax2 / 4) * k
        y = ax2_t + ax2_h - (val / ymax2) * ax2_h
        lines.append(f'<line x1="{ax2_l}" y1="{y:.1f}" x2="{ax2_l + ax2_w}" y2="{y:.1f}" stroke="{LIGHT_GRAY}" stroke-width="1"/>')
        lines.append(f'<text x="{ax2_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="10.5" fill="{TEXT_MUTED}">{val:.0f}%</text>')

    lines.append(f'<text x="{ax2_l + ax2_w / 2:.1f}" y="{ax2_t - 12}" text-anchor="middle" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{TEXT_DARK}">City Composition Within Each Group (%)</text>')
    slot2 = ax2_w / len(cities)
    for i, city in enumerate(cities):
        cx = ax2_l + (i + 0.5) * slot2
        bw = slot2 * 0.28
        c_val = float(city_balance_pct.loc["control", city])
        f_val = float(city_balance_pct.loc["free_delivery", city])
        ch = (c_val / ymax2) * ax2_h
        fh = (f_val / ymax2) * ax2_h
        lines.append(f'<rect x="{cx - bw - 2:.1f}" y="{ax2_t + ax2_h - ch:.1f}" width="{bw:.1f}" height="{ch:.1f}" rx="2" fill="{SLATE}"/>')
        lines.append(f'<rect x="{cx + 2:.1f}" y="{ax2_t + ax2_h - fh:.1f}" width="{bw:.1f}" height="{fh:.1f}" rx="2" fill="{INDIGO}"/>')
        lines.append(f'<text x="{cx - bw / 2 - 2:.1f}" y="{ax2_t + ax2_h - ch - 5:.1f}" text-anchor="middle" font-family="{FONT}" font-size="9.5" fill="{TEXT_DARK}">{c_val:.1f}%</text>')
        lines.append(f'<text x="{cx + bw / 2 + 2:.1f}" y="{ax2_t + ax2_h - fh - 5:.1f}" text-anchor="middle" font-family="{FONT}" font-size="9.5" fill="{INDIGO}">{f_val:.1f}%</text>')
        lines.append(f'<text x="{cx:.1f}" y="{ax2_t + ax2_h + 20}" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{TEXT_DARK}">{esc(city)}</text>')

    lines.append(f'<line x1="{ax2_l}" y1="{ax2_t + ax2_h}" x2="{ax2_l + ax2_w}" y2="{ax2_t + ax2_h}" stroke="{SLATE}" stroke-width="1.2"/>')
    lines.append(f'<line x1="{ax2_l}" y1="{ax2_t}" x2="{ax2_l}" y2="{ax2_t + ax2_h}" stroke="{SLATE}" stroke-width="1.2"/>')

    # Shared legend
    lines.append(f'<rect x="{ax2_l + 130}" y="{ax2_t + ax2_h + 40}" width="12" height="12" rx="2" fill="{SLATE}"/>')
    lines.append(f'<text x="{ax2_l + 148}" y="{ax2_t + ax2_h + 50}" font-family="{FONT}" font-size="11" fill="{TEXT_DARK}">control</text>')
    lines.append(f'<rect x="{ax2_l + 230}" y="{ax2_t + ax2_h + 40}" width="12" height="12" rx="2" fill="{INDIGO}"/>')
    lines.append(f'<text x="{ax2_l + 248}" y="{ax2_t + ax2_h + 50}" font-family="{FONT}" font-size="11" fill="{TEXT_DARK}">free_delivery</text>')

    lines.extend(svg_footer(w, h, "Source: Zippto Night Owl v1.1 cleaned customers_experiment.parquet (n = 42,000, incl. zero-order users)."))
    write_and_validate_svg(path, lines)
    return {"assigned_total": sum(vals)}


# ---------------------------------------------------------------------------
# Statistical Helper (no scipy required for exact 2-sided normal/chi2-1df p)
# ---------------------------------------------------------------------------

def chi2_df3_sf(x: float) -> float:
    """Exact upper-tail survival probability P(X >= x) for chi-square with df = 3."""
    if x <= 0:
        return 1.0
    return float(math.erfc(math.sqrt(x / 2.0)) + math.sqrt(2.0 * x / math.pi) * math.exp(-x / 2.0))


def two_prop_z_test(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    p1 = k1 / n1
    p2 = k2 / n2
    pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pool * (1.0 - pool) * (1.0 / n1 + 1.0 / n2))
    z = (p1 - p2) / se if se > 0 else 0.0
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    return float(z), float(p_val)


def welch_t_approx_p(x1: np.ndarray, x2: np.ndarray) -> tuple[float, float]:
    n1, n2 = len(x1), len(x2)
    v1, v2 = float(np.var(x1, ddof=1)), float(np.var(x2, ddof=1))
    se = math.sqrt(v1 / n1 + v2 / n2)
    t = (float(np.mean(x1)) - float(np.mean(x2))) / se if se > 0 else 0.0
    # Large-sample normal approximation (n > 20,000 per group)
    p_val = math.erfc(abs(t) / math.sqrt(2.0))
    return float(t), float(p_val)


def run_eda() -> dict[str, Any]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    # Load Phase 2 audit for reconciliation
    audit_p2 = json.loads((CLEAN_DIR / "cleaning_audit.json").read_text(encoding="utf-8"))

    d = pd.read_parquet(CLEAN_DIR / "delivered_orders.parquet")
    c = pd.read_parquet(CLEAN_DIR / "cancelled_orders.parquet")
    r = pd.read_parquet(CLEAN_DIR / "refunds.parquet")
    ce = pd.read_parquet(CLEAN_DIR / "customers_experiment.parquet")
    s = pd.read_parquet(CLEAN_DIR / "stores.parquet")
    ri = pd.read_parquet(CLEAN_DIR / "riders.parquet")
    cr = pd.read_parquet(CLEAN_DIR / "cost_rider_by_hour.parquet")

    # Enrich local copies with temporal helpers
    d["dt"] = pd.to_datetime(d["order_date_ist"])
    d["is_weekend"] = d["dt"].dt.dayofweek >= 5
    d["week_start"] = (d["dt"] - pd.to_timedelta(d["dt"].dt.dayofweek, unit="D")).dt.date
    d["week_num"] = ((d["dt"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    d["delay_min"] = d["delivered_minutes"] - d["promised_minutes"]

    c["dt"] = pd.to_datetime(c["order_date_ist"])
    c["week_num"] = ((c["dt"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    r["dt"] = pd.to_datetime(r["order_date_ist"])
    r["week_num"] = ((r["dt"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1

    # --- A. Dataset overview ---
    overview = {
        "delivered_total": int(len(d)),
        "delivered_pre_launch": int((~d["is_since_launch"]).sum()),
        "delivered_post_launch": int(d["is_since_launch"].sum()),
        "delivered_post_launch_day": int((d["is_since_launch"] & (~d["is_night"])).sum()),
        "delivered_post_launch_night": int((d["is_since_launch"] & d["is_night"]).sum()),
        "cancelled_total": int(len(c)),
        "cancelled_pre_launch": int((~c["is_since_launch"]).sum()),
        "cancelled_post_launch": int(c["is_since_launch"].sum()),
        "cancelled_post_launch_day": int((c["is_since_launch"] & (~c["is_night"])).sum()),
        "cancelled_post_launch_night": int((c["is_since_launch"] & c["is_night"]).sum()),
        "refunds_total": int(len(r)),
        "refunds_pre_launch": int((~r["is_since_launch"]).sum()),
        "refunds_post_launch": int(r["is_since_launch"].sum()),
        "refunds_post_launch_day": int((r["is_since_launch"] & (~r["is_night"])).sum()),
        "refunds_post_launch_night": int((r["is_since_launch"] & r["is_night"]).sum()),
        "customers_total": int(len(ce)),
        "stores_total": int(len(s)),
        "stores_night_enabled": int(s["night_enabled"].sum()),
        "stores_day_only": int((~s["night_enabled"]).sum()),
        "riders_total": int(len(ri)),
        "date_min_ist": str(d["order_date_ist"].min()),
        "date_max_ist": str(d["order_date_ist"].max()),
        "launch_date_ist": LAUNCH_DATE_STR,
        "calendar_days_total": int(d["order_date_ist"].nunique()),
        "calendar_days_pre_launch": int(d.loc[~d["is_since_launch"], "order_date_ist"].nunique()),
        "calendar_days_post_launch": int(d.loc[d["is_since_launch"], "order_date_ist"].nunique()),
        "delivered_source_system": {str(k): int(v) for k, v in d["source_system"].value_counts().to_dict().items()},
        "delivered_promo_code": {str(k): int(v) for k, v in d["promo_code"].fillna("NONE").value_counts().to_dict().items()},
        "delivered_delivery_fee": {str(float(k)): int(v) for k, v in d["delivery_fee"].value_counts().sort_index().to_dict().items()},
        "delivered_null_counts": {k: int(v) for k, v in d.drop(columns=["dt", "is_weekend", "week_start", "week_num", "delay_min"]).isna().sum().to_dict().items() if int(v) > 0},
        "cancelled_null_counts": {k: int(v) for k, v in c.drop(columns=["dt", "week_num"]).isna().sum().to_dict().items() if int(v) > 0},
        "refunds_null_counts": {k: int(v) for k, v in r.drop(columns=["dt", "week_num"]).isna().sum().to_dict().items() if int(v) > 0},
    }

    # --- B. Temporal analysis ---
    daily = (
        d.groupby(["order_date_ist", "is_since_launch", "is_weekend"], as_index=False)
        .agg(
            total=("order_id", "count"),
            day=("is_night", lambda x: int((~x).sum())),
            night=("is_night", lambda x: int(x.sum())),
            gmv=("gmv", "sum"),
        )
        .sort_values("order_date_ist")
        .reset_index(drop=True)
    )

    weekly = (
        d.groupby("week_num", as_index=False)
        .agg(
            week_start=("week_start", "min"),
            total=("order_id", "count"),
            day=("is_night", lambda x: int((~x).sum())),
            night=("is_night", lambda x: int(x.sum())),
            gmv=("gmv", "sum"),
        )
        .sort_values("week_num")
        .reset_index(drop=True)
    )
    weekly_records = [
        {
            "week_num": int(row["week_num"]),
            "week_start": str(row["week_start"]),
            "total": int(row["total"]),
            "day": int(row["day"]),
            "night": int(row["night"]),
            "gmv": round(float(row["gmv"]), 2),
        }
        for _, row in weekly.iterrows()
    ]

    hourly_all = d.groupby("order_hour_ist").size().rename("all_orders").reset_index()
    hourly_post = d.loc[d["is_since_launch"]].groupby("order_hour_ist").size().rename("post_orders").reset_index()
    hourly_gmv_post = d.loc[d["is_since_launch"]].groupby("order_hour_ist")["gmv"].mean().rename("mean_gmv_post").reset_index()
    hourly_merged = (
        pd.DataFrame({"order_hour_ist": list(range(24))})
        .merge(hourly_all, on="order_hour_ist", how="left")
        .merge(hourly_post, on="order_hour_ist", how="left")
        .merge(hourly_gmv_post, on="order_hour_ist", how="left")
        .fillna({"all_orders": 0, "post_orders": 0})
    )
    zero_order_hours = [int(h) for h in hourly_merged.loc[hourly_merged["all_orders"] == 0, "order_hour_ist"].tolist()]

    weekday_weekend = {}
    for (post, wknd), sub in daily.groupby(["is_since_launch", "is_weekend"]):
        key = f"{'post' if post else 'pre'}_{'weekend' if wknd else 'weekday'}"
        weekday_weekend[key] = {
            "days": int(len(sub)),
            "avg_total": round(float(sub["total"].mean()), 2),
            "avg_day": round(float(sub["day"].mean()), 2),
            "avg_night": round(float(sub["night"].mean()), 2),
        }

    # --- C. City & store analysis ---
    city_post = (
        d.loc[d["is_since_launch"]]
        .groupby("city", as_index=False)
        .agg(
            total=("order_id", "count"),
            day=("is_night", lambda x: int((~x).sum())),
            night=("is_night", lambda x: int(x.sum())),
            gmv_mean=("gmv", "mean"),
            gmv_median=("gmv", "median"),
            gmv_p95=("gmv", lambda x: float(x.quantile(0.95))),
            gmv_max=("gmv", "max"),
        )
        .sort_values("total", ascending=False)
        .reset_index(drop=True)
    )
    city_all = (
        d.groupby("city", as_index=False)
        .agg(
            all_delivered=("order_id", "count"),
            gmv_mean=("gmv", "mean"),
            gmv_median=("gmv", "median"),
            gmv_p25=("gmv", lambda x: float(x.quantile(0.25))),
            gmv_p75=("gmv", lambda x: float(x.quantile(0.75))),
            gmv_p95=("gmv", lambda x: float(x.quantile(0.95))),
            gmv_max=("gmv", "max"),
        )
        .sort_values("all_delivered", ascending=False)
        .reset_index(drop=True)
    )

    store_stats = (
        d.groupby(["store_id", "city", "night_enabled"], as_index=False)
        .agg(
            all_delivered=("order_id", "count"),
            post_delivered=("is_since_launch", "sum"),
            post_night=("is_night", lambda x: int((x & d.loc[x.index, "is_since_launch"]).sum())),
            mean_gmv=("gmv", "mean"),
        )
        .sort_values(["city", "night_enabled", "store_id"], ascending=[True, False, True])
        .reset_index(drop=True)
    )
    store_stats["post_delivered"] = store_stats["post_delivered"].astype(int)
    store_stats["all_delivered"] = store_stats["all_delivered"].astype(int)

    # Store-night completeness grid (16 night-enabled stores x 56 nights)
    post_dates = sorted(d.loc[d["is_since_launch"], "order_date_ist"].unique())
    ne_stores = sorted(s.loc[s["night_enabled"], "store_id"].unique())
    sn_grid = pd.MultiIndex.from_product([ne_stores, post_dates], names=["store_id", "order_date_ist"]).to_frame(index=False)
    sn_cnt = d.loc[d["is_since_launch"] & d["is_night"]].groupby(["store_id", "order_date_ist"]).size().rename("night_orders").reset_index()
    sn = sn_grid.merge(sn_cnt, on=["store_id", "order_date_ist"], how="left").fillna({"night_orders": 0})
    sn["night_orders"] = sn["night_orders"].astype(int)
    sn = sn.merge(s[["store_id", "city"]], on="store_id")
    store_night_summary = {
        "total_store_nights": int(len(sn)),
        "zero_order_store_nights": int((sn["night_orders"] == 0).sum()),
        "min_orders": int(sn["night_orders"].min()),
        "p25_orders": float(sn["night_orders"].quantile(0.25)),
        "median_orders": float(sn["night_orders"].median()),
        "mean_orders": round(float(sn["night_orders"].mean()), 2),
        "p75_orders": float(sn["night_orders"].quantile(0.75)),
        "max_orders": int(sn["night_orders"].max()),
        "by_city": {
            row["city"]: {
                "store_nights": int(row["store_nights"]),
                "zero_sn": int(row["zero_sn"]),
                "min": int(row["min"]),
                "mean": round(float(row["mean"]), 2),
                "max": int(row["max"]),
            }
            for _, row in sn.groupby("city", as_index=False)
            .agg(
                store_nights=("night_orders", "size"),
                zero_sn=("night_orders", lambda x: int((x == 0).sum())),
                min=("night_orders", "min"),
                mean=("night_orders", "mean"),
                max=("night_orders", "max"),
            )
            .iterrows()
        },
    }

    # --- D. Customer behaviour ---
    cust_all_freq = d.groupby("customer_id").size()
    cust_post_day = set(d.loc[d["is_since_launch"] & (~d["is_night"]), "customer_id"].unique())
    cust_post_night = set(d.loc[d["is_since_launch"] & d["is_night"], "customer_id"].unique())
    cust_night_freq = d.loc[d["is_since_launch"] & d["is_night"]].groupby("customer_id").size()

    freq_buckets_all = {
        str(k): int(v)
        for k, v in pd.cut(cust_all_freq, bins=[0, 1, 2, 5, 10, 20, 10000], labels=["1", "2", "3-5", "6-10", "11-20", "21+"])
        .value_counts()
        .sort_index()
        .to_dict()
        .items()
    }
    freq_buckets_night = {
        str(k): int(v)
        for k, v in pd.cut(cust_night_freq, bins=[0, 1, 2, 3, 5, 10, 10000], labels=["1", "2", "3", "4-5", "6-10", "11+"])
        .value_counts()
        .sort_index()
        .to_dict()
        .items()
    }
    customer_behaviour = {
        "unique_customers_all_16w": int(d["customer_id"].nunique()),
        "unique_customers_zero_delivered_all_16w": int(len(ce) - d["customer_id"].nunique()),
        "unique_customers_post_launch": int(d.loc[d["is_since_launch"], "customer_id"].nunique()),
        "post_launch_day_only_customers": int(len(cust_post_day - cust_post_night)),
        "post_launch_night_only_customers": int(len(cust_post_night - cust_post_day)),
        "post_launch_both_day_and_night_customers": int(len(cust_post_day & cust_post_night)),
        "post_launch_zero_delivered_customers": int(len(ce) - len(cust_post_day | cust_post_night)),
        "all_16w_freq_summary": {
            "min": int(cust_all_freq.min()),
            "p25": float(cust_all_freq.quantile(0.25)),
            "median": float(cust_all_freq.median()),
            "mean": round(float(cust_all_freq.mean()), 2),
            "p75": float(cust_all_freq.quantile(0.75)),
            "p90": float(cust_all_freq.quantile(0.90)),
            "max": int(cust_all_freq.max()),
        },
        "all_16w_freq_buckets": freq_buckets_all,
        "post_launch_night_freq_buckets": freq_buckets_night,
    }

    # --- E. Order value (GMV) analysis ---
    def gmv_summary(s_gmv: pd.Series) -> dict[str, Any]:
        return {
            "n": int(len(s_gmv)),
            "mean": round(float(s_gmv.mean()), 2),
            "std": round(float(s_gmv.std()), 2),
            "min": round(float(s_gmv.min()), 2),
            "p01": round(float(s_gmv.quantile(0.01)), 2),
            "p05": round(float(s_gmv.quantile(0.05)), 2),
            "p25": round(float(s_gmv.quantile(0.25)), 2),
            "median": round(float(s_gmv.median()), 2),
            "p75": round(float(s_gmv.quantile(0.75)), 2),
            "p95": round(float(s_gmv.quantile(0.95)), 2),
            "p99": round(float(s_gmv.quantile(0.99)), 2),
            "max": round(float(s_gmv.max()), 2),
        }

    post_day_gmv = d.loc[d["is_since_launch"] & (~d["is_night"]), "gmv"]
    post_night_gmv = d.loc[d["is_since_launch"] & d["is_night"], "gmv"]
    p99_all = float(d["gmv"].quantile(0.99))
    p01_all = float(d["gmv"].quantile(0.01))
    order_value = {
        "all_16w": gmv_summary(d["gmv"]),
        "pre_launch_day": gmv_summary(d.loc[~d["is_since_launch"], "gmv"]),
        "post_launch_day": gmv_summary(post_day_gmv),
        "post_launch_night": gmv_summary(post_night_gmv),
        "outliers_above_p99_count": int((d["gmv"] > p99_all).sum()),
        "outliers_below_p01_count": int((d["gmv"] < p01_all).sum()),
        "outliers_above_2000_inr": int((d["gmv"] >= 2000).sum()),
        "delivered_with_discount_count": int((d["discount"] > 0).sum()),
        "delivered_with_discount_pct": round(float((d["discount"] > 0).mean() * 100), 2),
        "max_discount_inr": round(float(d["discount"].max()), 2),
        "max_discount_pct_of_gmv": round(float((d["discount"] / d["gmv"]).max() * 100), 2),
    }

    # --- F. Operational analysis ---
    cancel_rows = [
        ("Pre-Launch Day", "06:00-23:59 IST", int((~c["is_since_launch"]).sum()), int((~d["is_since_launch"]).sum())),
        ("Post-Launch Day", "06:00-23:59 IST", int((c["is_since_launch"] & (~c["is_night"])).sum()), int((d["is_since_launch"] & (~d["is_night"])).sum())),
        ("Post-Launch Night", "00:00-03:59 IST", int((c["is_since_launch"] & c["is_night"]).sum()), int((d["is_since_launch"] & d["is_night"]).sum())),
    ]
    cancel_df = pd.DataFrame(cancel_rows, columns=["label_top", "label_bot", "cancels", "delivered"])
    cancel_df["attempts"] = cancel_df["cancels"] + cancel_df["delivered"]
    cancel_df["cancel_pct"] = cancel_df["cancels"] / cancel_df["attempts"] * 100.0

    # Refund hour comparison (all 16 weeks)
    ref_ord_hr = r.groupby("order_hour_ist").size().rename("order_hour_count").reset_index().rename(columns={"order_hour_ist": "hour"})
    ref_evt_hr = r.groupby("refund_hour_ist").size().rename("event_hour_count").reset_index().rename(columns={"refund_hour_ist": "hour"})
    ref_by_hour = (
        pd.DataFrame({"hour": list(range(24))})
        .merge(ref_ord_hr, on="hour", how="left")
        .merge(ref_evt_hr, on="hour", how="left")
        .fillna(0)
    )
    ref_by_hour["order_hour_count"] = ref_by_hour["order_hour_count"].astype(int)
    ref_by_hour["event_hour_count"] = ref_by_hour["event_hour_count"].astype(int)

    def ops_timeliness(sub: pd.DataFrame) -> dict[str, Any]:
        return {
            "n": int(len(sub)),
            "promised_minutes_values": [int(x) for x in sorted(sub["promised_minutes"].unique().tolist())],
            "mean_delivered_min": round(float(sub["delivered_minutes"].mean()), 2),
            "median_delivered_min": round(float(sub["delivered_minutes"].median()), 2),
            "p90_delivered_min": round(float(sub["delivered_minutes"].quantile(0.90)), 2),
            "max_delivered_min": round(float(sub["delivered_minutes"].max()), 2),
            "late_count": int((~sub["is_on_time"]).sum()),
            "on_time_count": int(sub["is_on_time"].sum()),
            "mean_delay_min": round(float(sub["delay_min"].mean()), 2),
        }

    refund_ratio = r["refund_gmv"].abs() / r["orig_gmv"]
    operational = {
        "cancellation_summary": cancel_df.to_dict(orient="records"),
        "refund_counts_by_cohort": {
            "pre_launch_day": int((~r["is_since_launch"]).sum()),
            "post_launch_day": int((r["is_since_launch"] & (~r["is_night"])).sum()),
            "post_launch_night": int((r["is_since_launch"] & r["is_night"]).sum()),
        },
        "refund_ratio_quantiles": {
            k: round(float(v), 4)
            for k, v in refund_ratio.quantile([0.0, 0.25, 0.5, 0.75, 0.95, 1.0]).to_dict().items()
        },
        "refund_reclassification_check": {
            "event_night_to_order_day": int((r["refund_event_is_night"] & (~r["is_night"])).sum()),
            "event_day_to_order_night": int(((~r["refund_event_is_night"]) & r["is_night"]).sum()),
            "event_postlaunch_to_prelaunch": int((r["refund_event_is_since_launch"] & (~r["is_since_launch"])).sum()),
        },
        "timeliness": {
            "pre_launch_day": ops_timeliness(d.loc[~d["is_since_launch"]]),
            "post_launch_day": ops_timeliness(d.loc[d["is_since_launch"] & (~d["is_night"])]),
            "post_launch_night": ops_timeliness(d.loc[d["is_since_launch"] & d["is_night"]]),
        },
    }

    # --- G. Experiment exploration (NO final lift / causal conclusions!) ---
    grp_counts = {str(k): int(v) for k, v in ce["experiment_group"].value_counts().to_dict().items()}
    n_f, n_c = grp_counts["free_delivery"], grp_counts["control"]
    exp_half = len(ce) / 2.0
    chi2_srm = ((n_f - exp_half) ** 2 + (n_c - exp_half) ** 2) / exp_half
    p_srm = math.erfc(math.sqrt(chi2_srm / 2.0))

    city_ct = pd.crosstab(ce["experiment_group"], ce["city"])
    city_balance_pct = (city_ct.div(city_ct.sum(axis=1), axis=0) * 100.0).round(2)

    # Chi-square test of city independence across groups
    observed = city_ct.values.astype(float)
    row_s = observed.sum(axis=1, keepdims=True)
    col_s = observed.sum(axis=0, keepdims=True)
    expected = (row_s @ col_s) / observed.sum()
    city_chi2 = float(((observed - expected) ** 2 / expected).sum())
    city_chi2_df = 3
    if city_ct.shape != (2, 4):
        raise ValueError(f"Expected 2x4 city balance contingency table (df=3), got {city_ct.shape}")
    city_chi2_p = chi2_df3_sf(city_chi2)

    ce["signup_dt"] = pd.to_datetime(ce["signup_date"])
    ce["signup_tenure_days"] = (pd.Timestamp(LAUNCH_DATE_STR) - ce["signup_dt"]).dt.days
    pre_d = d.loc[~d["is_since_launch"]].groupby("customer_id").agg(pre_orders=("order_id", "count"), pre_gmv=("gmv", "sum"))
    pre_c = c.loc[~c["is_since_launch"]].groupby("customer_id").size().rename("pre_cancels")
    ce_bal = (
        ce.merge(pre_d, on="customer_id", how="left")
        .merge(pre_c, on="customer_id", how="left")
        .fillna({"pre_orders": 0, "pre_gmv": 0.0, "pre_cancels": 0})
    )
    ce_bal["pre_active"] = (ce_bal["pre_orders"] > 0).astype(int)

    ctrl = ce_bal.loc[ce_bal["experiment_group"] == "control"]
    free = ce_bal.loc[ce_bal["experiment_group"] == "free_delivery"]
    t_tenure, p_tenure = welch_t_approx_p(free["signup_tenure_days"].to_numpy(), ctrl["signup_tenure_days"].to_numpy())
    t_pre_ord, p_pre_ord = welch_t_approx_p(free["pre_orders"].to_numpy(), ctrl["pre_orders"].to_numpy())
    t_pre_gmv, p_pre_gmv = welch_t_approx_p(free["pre_gmv"].to_numpy(), ctrl["pre_gmv"].to_numpy())
    z_pre_act, p_pre_act = two_prop_z_test(int(free["pre_active"].sum()), len(free), int(ctrl["pre_active"].sum()), len(ctrl))

    # Post-launch fee compliance check (manipulation check only; NO night-orders/user lift!)
    post_d_grp = d.loc[d["is_since_launch"]].merge(ce[["customer_id", "experiment_group"]], on="customer_id", validate="many_to_one")
    fee_compliance = {
        f"{'night' if night else 'day'}_{grp}_{float(fee)}": int(cnt)
        for (night, grp, fee), cnt in post_d_grp.groupby(["is_night", "experiment_group", "delivery_fee"]).size().to_dict().items()
    }
    post_active_by_grp = (
        post_d_grp.groupby("experiment_group")["customer_id"].nunique().to_dict()
    )

    experiment_exploration = {
        "assigned_counts": grp_counts,
        "srm_chi2": round(float(chi2_srm), 4),
        "srm_p_value": round(float(p_srm), 4),
        "city_balance_pct": city_balance_pct.to_dict(orient="index"),
        "city_balance_chi2_stat": round(city_chi2, 4),
        "city_balance_chi2_df": city_chi2_df,
        "city_balance_chi2_p_value": round(city_chi2_p, 4),
        "baseline_balance_checks": {
            "signup_tenure_days": {
                "control_mean": round(float(ctrl["signup_tenure_days"].mean()), 2),
                "free_delivery_mean": round(float(free["signup_tenure_days"].mean()), 2),
                "t_stat": round(t_tenure, 4),
                "p_value_normal_approx": round(p_tenure, 4),
            },
            "pre_launch_orders_per_user": {
                "control_mean": round(float(ctrl["pre_orders"].mean()), 4),
                "free_delivery_mean": round(float(free["pre_orders"].mean()), 4),
                "t_stat": round(t_pre_ord, 4),
                "p_value_normal_approx": round(p_pre_ord, 4),
            },
            "pre_launch_gmv_per_user": {
                "control_mean": round(float(ctrl["pre_gmv"].mean()), 2),
                "free_delivery_mean": round(float(free["pre_gmv"].mean()), 2),
                "t_stat": round(t_pre_gmv, 4),
                "p_value_normal_approx": round(p_pre_gmv, 4),
            },
            "pre_launch_active_pct": {
                "control_pct": round(float(ctrl["pre_active"].mean() * 100), 2),
                "free_delivery_pct": round(float(free["pre_active"].mean() * 100), 2),
                "z_stat": round(z_pre_act, 4),
                "p_value": round(p_pre_act, 4),
            },
        },
        "delivery_fee_compliance_counts": fee_compliance,
        "post_launch_any_delivered_users": {str(k): int(v) for k, v in post_active_by_grp.items()},
    }

    # --- Generate all 7 charts ---
    chart_checks = {
        "01_daily_order_trend.svg": plot_daily_order_trend(daily, FIG_DIR / "01_daily_order_trend.svg"),
        "02_hourly_demand_ist.svg": plot_hourly_demand(hourly_post, FIG_DIR / "02_hourly_demand_ist.svg"),
        "03_city_order_volume.svg": plot_city_order_volume(city_post, FIG_DIR / "03_city_order_volume.svg"),
        "04_weekly_night_vs_day.svg": plot_weekly_night_vs_day(weekly, FIG_DIR / "04_weekly_night_vs_day.svg"),
        "05_gmv_distribution.svg": plot_gmv_distribution(post_day_gmv, post_night_gmv, FIG_DIR / "05_gmv_distribution.svg"),
        "06_refund_cancellation_patterns.svg": plot_refund_and_cancel_patterns(
            cancel_df, ref_by_hour, FIG_DIR / "06_refund_cancellation_patterns.svg"
        ),
        "07_experiment_group_overview.svg": plot_experiment_overview(
            grp_counts, city_balance_pct, p_srm, FIG_DIR / "07_experiment_group_overview.svg"
        ),
    }

    # --- Phase 3 Validation Checks ---
    validations = {
        "reconciles_delivered_with_phase2": len(d) == audit_p2["after_cleaning_counts"]["delivered_orders"],
        "reconciles_cancelled_with_phase2": len(c) == audit_p2["after_cleaning_counts"]["cancelled_orders"],
        "reconciles_refunds_with_phase2": len(r) == audit_p2["after_cleaning_counts"]["refund_rows"],
        "reconciles_customers_with_phase2": len(ce) == audit_p2["customers_experiment"]["total_assigned_customers"],
        "no_duplicate_order_ids": bool(d["order_id"].is_unique and c["order_id"].is_unique and r["refund_order_id"].is_unique and ce["customer_id"].is_unique),
        "timezone_ist_verified": bool(
            str(d["order_created_at_ist"].dt.tz) == IST_TZ
            and str(c["order_created_at_ist"].dt.tz) == IST_TZ
            and str(r["order_created_at_ist"].dt.tz) == IST_TZ
            and str(r["refund_created_at_ist"].dt.tz) == IST_TZ
        ),
        "daily_weekly_hourly_city_store_sums_exact": (
            int(daily["total"].sum())
            == int(weekly["total"].sum())
            == int(hourly_merged["all_orders"].sum())
            == int(city_all["all_delivered"].sum())
            == int(store_stats["all_delivered"].sum())
            == len(d)
        ),
        "post_launch_day_plus_night_exact": (
            overview["delivered_post_launch_day"] + overview["delivered_post_launch_night"]
            == overview["delivered_post_launch"]
        ),
        "experiment_city_crosstab_sums_to_42000": int(city_ct.values.sum()) == len(ce),
        "chart_01_matches_daily_totals": chart_checks["01_daily_order_trend.svg"]["series_total_sum"] == len(d),
        "chart_02_matches_post_launch_total": chart_checks["02_hourly_demand_ist.svg"]["series_post_sum"] == overview["delivered_post_launch"],
        "chart_03_matches_post_launch_city_totals": chart_checks["03_city_order_volume.svg"]["series_total_sum"] == overview["delivered_post_launch"],
        "chart_04_matches_weekly_totals": chart_checks["04_weekly_night_vs_day.svg"]["series_total_sum"] == len(d),
        "chart_05_matches_gmv_counts": (
            chart_checks["05_gmv_distribution.svg"]["day_n"] == overview["delivered_post_launch_day"]
            and chart_checks["05_gmv_distribution.svg"]["night_n"] == overview["delivered_post_launch_night"]
        ),
        "chart_06_matches_cancels_and_refunds": (
            chart_checks["06_refund_cancellation_patterns.svg"]["total_cancels"] == len(c)
            and chart_checks["06_refund_cancellation_patterns.svg"]["refund_order_hour_sum"] == len(r)
            and chart_checks["06_refund_cancellation_patterns.svg"]["refund_event_hour_sum"] == len(r)
        ),
        "chart_07_matches_assigned_customers": chart_checks["07_experiment_group_overview.svg"]["assigned_total"] == len(ce),
    }

    failed = [k for k, v in validations.items() if not v]
    if failed:
        raise AssertionError(f"Phase 3 EDA validations failed: {failed}")

    metrics: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "overview": overview,
        "temporal": {
            "daily_min_total": int(daily["total"].min()),
            "daily_max_total": int(daily["total"].max()),
            "daily_avg_pre_launch": round(float(daily.loc[~daily["is_since_launch"], "total"].mean()), 2),
            "daily_avg_post_launch_total": round(float(daily.loc[daily["is_since_launch"], "total"].mean()), 2),
            "daily_avg_post_launch_day": round(float(daily.loc[daily["is_since_launch"], "day"].mean()), 2),
            "daily_avg_post_launch_night": round(float(daily.loc[daily["is_since_launch"], "night"].mean()), 2),
            "zero_order_hours_ist": zero_order_hours,
            "weekday_weekend": weekday_weekend,
            "weekly": weekly_records,
            "hourly_post_launch": [
                {
                    "hour": int(row["order_hour_ist"]),
                    "post_orders": int(row["post_orders"]),
                    "mean_gmv_post": None if pd.isna(row["mean_gmv_post"]) else round(float(row["mean_gmv_post"]), 2),
                }
                for _, row in hourly_merged.iterrows()
            ],
        },
        "city_post_launch": city_post.round(2).to_dict(orient="records"),
        "city_all_16w": city_all.round(2).to_dict(orient="records"),
        "store_stats": store_stats.round(2).to_dict(orient="records"),
        "store_night_summary": store_night_summary,
        "customer_behaviour": customer_behaviour,
        "order_value": order_value,
        "operational": operational,
        "experiment_exploration": experiment_exploration,
        "charts": sorted(chart_checks.keys()),
        "validations": validations,
    }

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    out = run_eda()
    print(f"Generated {len(out['charts'])} SVG charts in {FIG_DIR.relative_to(REPO_ROOT)}/")
    print(f"Saved metrics summary to {METRICS_PATH.relative_to(REPO_ROOT)}")
    print("Validations passed:", sum(out["validations"].values()), "/", len(out["validations"]))
    print(json.dumps(out["validations"], indent=2))
