"""Midnight-ocean design system for The 00:00 IST Ledger.

Preserves the exact approved Midnight Ocean palette with restrained accents,
zero glow/clutter, responsive CSS grids, and a matching Altair Vega-Lite theme.
"""

from __future__ import annotations

import altair as alt

PALETTE = {
    "bg_main": "#041C27",
    "bg_section": "#0B303D",
    "bg_card": "#164955",
    "border": "#215C6A",
    "border_subtle": "rgba(131, 220, 224, 0.16)",
    "accent_primary": "#29C5CF",
    "accent_secondary": "#83DCE0",
    "highlight_gold": "#E8BC83",
    "text_primary": "#F1F5F4",
    "text_secondary": "#91ABB5",
    "negative": "#F0786A",
    "grid": "rgba(145, 171, 181, 0.13)",
    "zero_line": "rgba(241, 245, 244, 0.42)",
}

SERIF_STACK = "'Georgia', 'Iowan Old Style', 'Palatino Linotype', 'Times New Roman', serif"
SANS_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"


def register_altair_theme() -> None:
    """Register and enable the consistent midnight-ocean Altair theme."""

    def _theme() -> dict:
        return {
            "config": {
                "background": "transparent",
                "padding": {"left": 6, "right": 14, "top": 6, "bottom": 4},
                "view": {"stroke": "transparent"},
                "font": SANS_STACK,
                "title": {
                    "font": SERIF_STACK,
                    "fontSize": 16,
                    "fontWeight": 600,
                    "color": PALETTE["text_primary"],
                    "subtitleFont": SANS_STACK,
                    "subtitleFontSize": 11.5,
                    "subtitleColor": PALETTE["text_secondary"],
                    "subtitlePadding": 4,
                    "anchor": "start",
                    "offset": 10,
                },
                "axis": {
                    "domain": False,
                    "ticks": False,
                    "labelColor": PALETTE["text_secondary"],
                    "labelFontSize": 11,
                    "labelFont": SANS_STACK,
                    "labelPadding": 6,
                    "titleColor": PALETTE["text_secondary"],
                    "titleFontSize": 11,
                    "titleFontWeight": 500,
                    "titlePadding": 8,
                    "gridColor": PALETTE["grid"],
                    "gridDash": [2, 3],
                },
                "legend": {
                    "labelColor": PALETTE["text_secondary"],
                    "titleColor": PALETTE["text_secondary"],
                    "labelFontSize": 11,
                    "titleFontSize": 10.5,
                    "symbolSize": 75,
                    "orient": "top",
                    "direction": "horizontal",
                    "offset": 6,
                    "padding": 0,
                    "columnPadding": 14,
                },
                "range": {
                    "category": [
                        PALETTE["accent_primary"],
                        PALETTE["highlight_gold"],
                        PALETTE["accent_secondary"],
                        PALETTE["negative"],
                        PALETTE["text_secondary"],
                    ]
                },
            }
        }

    alt.themes.register("midnight_ocean", _theme)
    alt.themes.enable("midnight_ocean")


def get_custom_css() -> str:
    p = PALETTE
    return f"""
<style>
/* ---- Base Canvas & Typography ---- */
html, body, [data-testid="stAppViewContainer"] {{
    background-color: {p["bg_main"]} !important;
    color: {p["text_primary"]} !important;
    font-family: {SANS_STACK} !important;
}}

[data-testid="stHeader"] {{
    background-color: rgba(4, 28, 39, 0.92) !important;
    border-bottom: 1px solid {p["border_subtle"]};
}}

.block-container {{
    max-width: 1380px !important;
    padding-top: 1.15rem !important;
    padding-bottom: 2.5rem !important;
    padding-left: 1.6rem !important;
    padding-right: 1.6rem !important;
}}

/* ---- Sidebar ---- */
[data-testid="stSidebar"] {{
    background-color: {p["bg_section"]} !important;
    border-right: 1px solid {p["border_subtle"]} !important;
}}

[data-testid="stSidebar"] > div:first-child {{
    padding-top: 1.2rem;
}}

[data-testid="stSidebar"] * {{
    color: {p["text_primary"]};
}}

[data-testid="stSidebar"] label {{
    color: {p["text_secondary"]} !important;
    font-size: 0.72rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.06em !important;
    text-transform: uppercase !important;
}}

/* ---- Headings ---- */
h1, h2, h3, .ledger-serif {{
    font-family: {SERIF_STACK} !important;
    color: {p["text_primary"]} !important;
    letter-spacing: -0.01em;
}}

/* ---- Hero Header with Restrained Midnight Skyline & Contours ---- */
.ledger-hero {{
    position: relative;
    overflow: hidden;
    background-color: {p["bg_section"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 12px;
    padding: 1.35rem 1.7rem 1.2rem 1.7rem;
    margin-bottom: 1.1rem;
}}

.ledger-hero-art {{
    position: absolute;
    right: 0;
    bottom: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
}}

.ledger-hero-inner {{
    position: relative;
    z-index: 2;
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 1.2rem;
    flex-wrap: wrap;
}}

.ledger-brand-row {{
    display: flex;
    align-items: center;
    gap: 0.85rem;
    margin-bottom: 0.35rem;
}}

.ledger-emblem {{
    flex: 0 0 42px;
    width: 42px;
    height: 42px;
}}

.ledger-hero-eyebrow {{
    font-family: {SANS_STACK};
    font-size: 0.69rem;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: {p["accent_secondary"]};
    margin: 0 0 0.15rem 0;
}}

.ledger-hero-title {{
    font-family: {SERIF_STACK};
    font-size: 1.85rem;
    font-weight: 600;
    line-height: 1.12;
    color: {p["text_primary"]};
    margin: 0;
}}

.ledger-hero-subtitle {{
    font-family: {SANS_STACK};
    font-size: 0.88rem;
    color: {p["text_secondary"]};
    max-width: 72ch;
    margin: 0.45rem 0 0 0;
    line-height: 1.45;
}}

.ledger-hero-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.48rem;
    margin-top: 0.85rem;
}}

.ledger-pill {{
    display: inline-flex;
    align-items: center;
    padding: 0.22rem 0.62rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 500;
    color: {p["text_primary"]};
    background-color: rgba(4, 28, 39, 0.72);
    border: 1px solid {p["border_subtle"]};
}}

.ledger-pill-gold {{
    color: {p["highlight_gold"]};
    border-color: rgba(232, 188, 131, 0.34);
}}

.ledger-pill-teal {{
    color: {p["accent_secondary"]};
    border-color: rgba(41, 197, 207, 0.34);
}}

/* ---- Responsive Primary KPI Strip (4 up -> 2x2 -> 1 col automatically) ---- */
.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 0.85rem;
    margin-bottom: 0.3rem;
}}

.kpi-card {{
    background-color: {p["bg_card"]};
    border: 1px solid {p["border_subtle"]};
    border-top: 2px solid {p["accent_primary"]};
    border-radius: 10px;
    padding: 0.95rem 1.05rem 0.9rem 1.05rem;
    box-sizing: border-box;
    min-width: 0;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}}

.kpi-card-negative {{
    border-top-color: {p["negative"]};
}}

.kpi-card-gold {{
    border-top-color: {p["highlight_gold"]};
}}

.kpi-label {{
    font-size: 0.70rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: {p["text_secondary"]};
    margin-bottom: 0.38rem;
}}

.kpi-value {{
    font-family: {SANS_STACK};
    font-size: 1.72rem;
    font-weight: 700;
    line-height: 1.12;
    font-variant-numeric: tabular-nums;
    color: {p["text_primary"]};
    margin-bottom: 0.3rem;
}}

.kpi-value-negative {{ color: {p["negative"]}; }}
.kpi-value-gold {{ color: {p["highlight_gold"]}; }}
.kpi-value-teal {{ color: {p["accent_secondary"]}; }}

.kpi-sub {{
    font-size: 0.78rem;
    color: {p["text_secondary"]};
    line-height: 1.36;
}}

/* ---- Secondary Inline Metric Strip (inside analytical sections) ---- */
.micro-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
    gap: 0.75rem;
    margin-bottom: 0.85rem;
}}

.micro-card {{
    background-color: {p["bg_section"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 9px;
    padding: 0.72rem 0.92rem;
    min-width: 0;
}}

.micro-label {{
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: {p["text_secondary"]};
    margin-bottom: 0.22rem;
}}

.micro-value {{
    font-size: 1.24rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    color: {p["text_primary"]};
    line-height: 1.18;
}}

.micro-sub {{
    font-size: 0.74rem;
    color: {p["text_secondary"]};
    margin-top: 0.16rem;
    line-height: 1.32;
}}

/* ---- Section Headings ---- */
.section-header {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.4rem 1rem;
    border-bottom: 1px solid {p["border_subtle"]};
    padding-bottom: 0.38rem;
    margin: 1.35rem 0 0.8rem 0;
}}

.section-title {{
    font-family: {SERIF_STACK};
    font-size: 1.22rem;
    font-weight: 600;
    color: {p["text_primary"]};
    margin: 0;
}}

.section-kicker {{
    font-size: 0.74rem;
    color: {p["text_secondary"]};
    letter-spacing: 0.02em;
}}

/* ---- Streamlit Bordered Panel Wrappers ---- */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {p["bg_section"]} !important;
    border: 1px solid {p["border_subtle"]} !important;
    border-radius: 10px !important;
    padding: 0.75rem 0.95rem 0.65rem 0.95rem !important;
}}

[data-testid="stVerticalBlockBorderWrapper"] > div {{
    gap: 0.45rem !important;
}}

.panel-note {{
    font-size: 0.79rem;
    color: {p["text_secondary"]};
    line-height: 1.42;
    padding-top: 0.2rem;
    border-top: 1px solid rgba(131, 220, 224, 0.09);
}}

/* ---- Responsive Decision Brief (symmetric 2x2 on laptop/desktop, 1-col on mobile) ---- */
.brief-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.85rem;
}}

@media (max-width: 720px) {{
    .brief-grid {{
        grid-template-columns: 1fr;
    }}
}}

.brief-item {{
    background-color: {p["bg_section"]};
    border: 1px solid {p["border_subtle"]};
    border-left: 3px solid {p["accent_primary"]};
    border-radius: 9px;
    padding: 0.82rem 0.95rem;
    min-width: 0;
}}

.brief-item-gold {{ border-left-color: {p["highlight_gold"]}; }}
.brief-item-negative {{ border-left-color: {p["negative"]}; }}

.brief-q {{
    font-size: 0.70rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: {p["accent_secondary"]};
    margin-bottom: 0.28rem;
}}

.brief-q-gold {{ color: {p["highlight_gold"]}; }}
.brief-q-neg {{ color: {p["negative"]}; }}

.brief-a {{
    font-size: 0.85rem;
    color: {p["text_primary"]};
    line-height: 1.46;
}}

/* ---- Compact Scope Banner ---- */
.scope-banner {{
    background-color: {p["bg_section"]};
    border: 1px solid rgba(232, 188, 131, 0.24);
    border-left: 3px solid {p["highlight_gold"]};
    border-radius: 8px;
    padding: 0.68rem 0.95rem;
    font-size: 0.79rem;
    color: {p["text_secondary"]};
    line-height: 1.44;
    margin-top: 1.05rem;
}}

.scope-banner strong {{ color: {p["highlight_gold"]}; }}

/* ---- Sidebar Brand & Navigation ---- */
.nav-brand {{
    display: flex;
    align-items: center;
    gap: 0.6rem;
    padding: 0.2rem 0 0.85rem 0;
    border-bottom: 1px solid {p["border_subtle"]};
    margin-bottom: 0.9rem;
}}

.nav-brand-title {{
    font-family: {SERIF_STACK};
    font-size: 1.08rem;
    font-weight: 600;
    color: {p["text_primary"]};
    line-height: 1.15;
}}

.nav-brand-sub {{
    font-size: 0.66rem;
    color: {p["accent_secondary"]};
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-top: 0.14rem;
}}

.nav-caption {{
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {p["text_secondary"]};
    margin: 0.2rem 0 0.45rem 0;
}}

.nav-item {{
    padding: 0.44rem 0.68rem;
    border-radius: 7px;
    margin-bottom: 0.25rem;
    font-size: 0.83rem;
    border: 1px solid transparent;
    color: {p["text_secondary"]};
    display: flex;
    justify-content: space-between;
    align-items: center;
}}

.nav-item-active {{
    background-color: {p["bg_card"]};
    border-color: rgba(41, 197, 207, 0.35);
    color: {p["text_primary"]};
    font-weight: 600;
}}

.nav-badge {{
    font-size: 0.62rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: {p["text_secondary"]};
}}

.nav-badge-active {{ color: {p["accent_primary"]}; }}

.sidebar-meta {{
    font-size: 0.77rem;
    color: {p["text_secondary"]};
    line-height: 1.56;
}}

.sidebar-meta code {{
    color: {p["accent_secondary"]};
    font-size: 0.74rem;
}}

/* ---- Financial Ledger Table ---- */
.ledger-table-wrap {{
    width: 100%;
    overflow-x: auto;
    border: 1px solid {p["border_subtle"]};
    border-radius: 10px;
    background-color: {p["bg_section"]};
}}

table.ledger-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.80rem;
    font-variant-numeric: tabular-nums;
}}

table.ledger-table thead th {{
    text-align: left;
    padding: 0.54rem 0.52rem;
    font-size: 0.67rem;
    font-weight: 600;
    letter-spacing: 0.045em;
    text-transform: uppercase;
    color: {p["accent_secondary"]};
    background-color: {p["bg_card"]};
    border-bottom: 1px solid {p["border"]};
    white-space: nowrap;
}}

table.ledger-table thead th.num,
table.ledger-table tbody td.num {{
    text-align: right;
    white-space: nowrap;
}}

table.ledger-table tbody td {{
    padding: 0.52rem 0.52rem;
    color: {p["text_primary"]};
    border-bottom: 1px solid rgba(131, 220, 224, 0.10);
    white-space: nowrap;
}}

table.ledger-table tbody tr:hover td {{
    background-color: rgba(22, 73, 85, 0.45);
}}

table.ledger-table tbody tr.row-total td {{
    font-weight: 700;
    background-color: rgba(22, 73, 85, 0.62);
    border-top: 1px solid {p["border"]};
    border-bottom: none;
}}

table.ledger-table tbody tr.row-highlight td {{
    background-color: rgba(41, 197, 207, 0.11);
}}

.neg-text {{ color: {p["negative"]} !important; font-weight: 600; }}
.pos-text {{ color: {p["accent_secondary"]} !important; font-weight: 600; }}
.gold-text {{ color: {p["highlight_gold"]} !important; font-weight: 600; }}

/* ---- Widgets & Footer ---- */
[data-baseweb="select"] > div {{
    background-color: {p["bg_main"]} !important;
    border-color: {p["border_subtle"]} !important;
    color: {p["text_primary"]} !important;
    border-radius: 7px !important;
}}

.ledger-footer {{
    margin-top: 1.4rem;
    padding-top: 0.75rem;
    border-top: 1px solid {p["border_subtle"]};
    font-size: 0.74rem;
    color: {p["text_secondary"]};
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.4rem 1rem;
}}

/* ---- Laptop-width tightening ---- */
@media (max-width: 1180px) {{
    .block-container {{
        padding-left: 1.15rem !important;
        padding-right: 1.15rem !important;
    }}
    .ledger-hero-title {{ font-size: 1.62rem; }}
    .kpi-value {{ font-size: 1.52rem; }}
}}
</style>
"""
