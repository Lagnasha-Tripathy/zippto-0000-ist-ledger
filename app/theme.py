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
    padding-top: 4.15rem !important;
    padding-bottom: 6.8rem !important;
    padding-left: 1.45rem !important;
    padding-right: 1.45rem !important;
}}

/* ---- Sidebar ---- */
[data-testid="stSidebar"] {{
    background-color: {p["bg_section"]} !important;
    border-right: 1px solid {p["border_subtle"]} !important;
}}

[data-testid="stSidebar"] > div:first-child {{
    padding-top: 0.65rem;
    padding-bottom: 0.75rem;
}}

[data-testid="stSidebarUserContent"] {{
    padding-top: 0.55rem !important;
    padding-bottom: 0.75rem !important;
}}

[data-testid="stSidebar"] * {{
    color: {p["text_primary"]};
}}

[data-testid="stSidebar"] [role="radiogroup"] {{
    gap: 0.12rem !important;
}}

[data-testid="stSidebar"] [role="radiogroup"] label {{
    color: {p["text_primary"]} !important;
    font-size: 0.78rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.01em !important;
    text-transform: none !important;
    padding: 0.26rem 0.52rem !important;
    border-radius: 7px !important;
    border: 1px solid transparent !important;
    transition: background-color 0.14s ease, border-color 0.14s ease;
    width: 100% !important;
    box-sizing: border-box !important;
    margin-bottom: 0 !important;
}}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {{
    background-color: rgba(22, 73, 85, 0.52) !important;
    border-color: rgba(131, 220, 224, 0.16) !important;
}}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{
    background-color: rgba(22, 73, 85, 0.85) !important;
    border-color: rgba(41, 197, 207, 0.42) !important;
    border-left: 3px solid {p["accent_primary"]} !important;
}}

[data-testid="stSidebar"] [role="radiogroup"] label p {{
    font-size: 0.79rem !important;
    line-height: 1.25 !important;
    margin: 0 !important;
    color: {p["text_primary"]} !important;
}}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {{
    color: {p["accent_secondary"]} !important;
    font-weight: 600 !important;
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
    padding: 1.12rem 1.5rem 1.0rem 1.5rem;
    margin-bottom: 0.9rem;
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
    padding: 0.85rem 1.05rem 1.05rem 1.05rem !important;
    height: auto !important;
    min-height: 0 !important;
    overflow: visible !important;
    box-sizing: border-box !important;
}}

[data-testid="stVerticalBlockBorderWrapper"] > div {{
    gap: 0.5rem !important;
    height: auto !important;
    min-height: 0 !important;
}}

[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdown"],
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] {{
    height: auto !important;
    min-height: 0 !important;
    overflow: visible !important;
}}

[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] > p:last-child {{
    margin-bottom: 0 !important;
}}

.panel-note {{
    box-sizing: border-box;
    width: 100%;
    font-size: 0.79rem;
    color: {p["text_secondary"]};
    line-height: 1.48;
    padding: 10px 12px 10px 12px;
    margin: 6px 0 2px 0;
    border-top: 1px solid rgba(131, 220, 224, 0.14);
    overflow-wrap: break-word;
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
    padding: 0.05rem 0 0.55rem 0;
    border-bottom: 1px solid {p["border_subtle"]};
    margin-bottom: 0.45rem;
}}

.nav-brand-title {{
    font-family: {SERIF_STACK};
    font-size: 1.06rem;
    font-weight: 600;
    color: {p["text_primary"]};
    line-height: 1.16;
}}

.nav-brand-sub {{
    font-size: 0.62rem;
    color: {p["accent_secondary"]};
    letter-spacing: 0.07em;
    text-transform: uppercase;
    margin-top: 0.18rem;
    line-height: 1.25;
}}

.nav-caption {{
    font-size: 0.64rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: {p["text_secondary"]};
    margin: 0.05rem 0 0.36rem 0.08rem;
}}

/* ---- Executive Decision Callout ---- */
.decision-callout {{
    background: linear-gradient(135deg, rgba(22, 73, 85, 0.94), rgba(11, 48, 61, 0.98));
    border: 1px solid rgba(232, 188, 131, 0.36);
    border-left: 4px solid {p["highlight_gold"]};
    border-radius: 10px;
    padding: 0.95rem 1.15rem;
    margin: 0.25rem 0 0.95rem 0;
}}

.decision-callout-tag {{
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: {p["highlight_gold"]};
    margin-bottom: 0.28rem;
}}

.decision-callout-title {{
    font-family: {SERIF_STACK};
    font-size: 1.08rem;
    font-weight: 600;
    color: {p["text_primary"]};
    line-height: 1.32;
    margin: 0 0 0.24rem 0;
}}

.decision-callout-body {{
    font-size: 0.83rem;
    color: {p["text_secondary"]};
    line-height: 1.44;
    margin: 0;
}}

/* ---- Compact Filter Scope Note ---- */
.filter-scope-note {{
    background-color: rgba(11, 48, 61, 0.72);
    border: 1px solid {p["border_subtle"]};
    border-left: 3px solid {p["accent_primary"]};
    border-radius: 7px;
    padding: 0.44rem 0.78rem;
    font-size: 0.75rem;
    color: {p["text_secondary"]};
    margin: 0.1rem 0 0.75rem 0;
    line-height: 1.38;
}}

.filter-scope-note strong {{ color: {p["accent_secondary"]}; }}

/* ---- Sidebar Structured Info Cards & Footer ---- */
.sidebar-divider {{
    border: 0;
    border-top: 1px solid rgba(131, 220, 224, 0.14);
    margin: 0.42rem 0;
}}

.sidebar-card {{
    background-color: rgba(4, 28, 39, 0.46);
    border: 1px solid rgba(131, 220, 224, 0.14);
    border-radius: 9px;
    padding: 0.46rem 0.66rem;
    margin-bottom: 0.38rem;
    box-sizing: border-box;
}}

.sidebar-card-teal {{
    border-left: 2.5px solid {p["accent_primary"]};
}}

.sidebar-card-gold {{
    border-color: rgba(232, 188, 131, 0.26);
    border-left: 2.5px solid {p["highlight_gold"]};
}}

.sidebar-card-title {{
    font-size: 0.63rem;
    font-weight: 700;
    letter-spacing: 0.085em;
    text-transform: uppercase;
    color: {p["accent_secondary"]};
    margin: 0 0 0.3rem 0;
    line-height: 1.2;
}}

.sidebar-card-title-gold {{
    color: {p["highlight_gold"]};
}}

.sidebar-card-body {{
    font-size: 0.72rem;
    color: {p["text_secondary"]};
    line-height: 1.44;
    margin: 0;
}}

.sidebar-kv-row {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.45rem;
    padding: 0.15rem 0;
    border-bottom: 1px dashed rgba(131, 220, 224, 0.09);
    font-size: 0.70rem;
    line-height: 1.28;
}}

.sidebar-kv-row:last-child {{
    border-bottom: none;
    padding-bottom: 0;
}}

.sidebar-kv-row .sk {{
    color: {p["text_secondary"]};
    flex: 0 1 auto;
    min-width: 0;
}}

.sidebar-kv-row .sv {{
    color: {p["text_primary"]};
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    text-align: right;
    white-space: nowrap;
}}

.sidebar-kv-row .sv-gold {{
    color: {p["highlight_gold"]};
}}

.sidebar-kv-row .sv-teal {{
    color: {p["accent_secondary"]};
}}

.sidebar-card code {{
    color: {p["accent_secondary"]};
    font-size: 0.69rem;
    background: rgba(22, 73, 85, 0.55);
    padding: 0.04rem 0.26rem;
    border-radius: 4px;
}}

.sidebar-foot {{
    margin-top: 0.36rem;
    padding-top: 0.4rem;
    border-top: 1px solid rgba(131, 220, 224, 0.14);
    font-size: 0.65rem;
    color: {p["text_secondary"]};
    line-height: 1.36;
}}

.sidebar-foot strong {{
    color: {p["text_primary"]};
    font-weight: 600;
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
    box-sizing: border-box;
    width: 100%;
    margin-top: 1.15rem;
    margin-bottom: 0.5rem;
    padding: 16px 20px 18px 20px;
    background-color: {p["bg_section"]};
    border: 1px solid {p["border_subtle"]};
    border-top: 1px solid rgba(131, 220, 224, 0.24);
    border-radius: 9px;
    font-size: 0.75rem;
    line-height: 1.48;
    color: {p["text_secondary"]};
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px 24px;
}}

.ledger-footer span {{
    display: inline-block;
    min-width: 0;
    overflow-wrap: anywhere;
}}

/* ---- One-Line Chart Insight Strip ---- */
.insight-line {{
    box-sizing: border-box;
    width: 100%;
    height: auto;
    min-height: 0;
    font-size: 0.785rem;
    color: {p["text_secondary"]};
    line-height: 1.5;
    padding: 10px 14px 12px 14px;
    margin: 8px 0 4px 0;
    border-top: 1px solid rgba(131, 220, 224, 0.16);
    overflow-wrap: break-word;
    word-break: break-word;
}}

.insight-line strong {{
    color: {p["accent_secondary"]};
    font-weight: 600;
}}

/* ---- Compact Glossary Strip ---- */
.glossary-bar {{
    font-size: 0.71rem;
    color: {p["text_secondary"]};
    line-height: 1.5;
    margin: 0.35rem 0 0.75rem 0;
    padding: 0.38rem 0.72rem;
    border-radius: 7px;
    background-color: rgba(11, 48, 61, 0.56);
    border: 1px solid rgba(131, 220, 224, 0.11);
}}

.glossary-bar b {{
    color: {p["highlight_gold"]};
    font-weight: 600;
}}

/* ---- Compact Typography for CFO Memo & AI Judgment Docs ---- */
[data-testid="stTabs"] [data-testid="stMarkdownContainer"] h1 {{
    font-family: {SERIF_STACK} !important;
    font-size: 1.28rem !important;
    line-height: 1.24 !important;
    margin: 0.3rem 0 0.55rem 0 !important;
    color: {p["text_primary"]} !important;
    border-bottom: 1px solid {p["border_subtle"]};
    padding-bottom: 0.32rem;
}}

[data-testid="stTabs"] [data-testid="stMarkdownContainer"] h2 {{
    font-family: {SERIF_STACK} !important;
    font-size: 1.02rem !important;
    line-height: 1.28 !important;
    margin: 0.9rem 0 0.35rem 0 !important;
    color: {p["accent_secondary"]} !important;
}}

[data-testid="stTabs"] [data-testid="stMarkdownContainer"] h3 {{
    font-family: {SANS_STACK} !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    line-height: 1.32 !important;
    margin: 0.65rem 0 0.22rem 0 !important;
    color: {p["highlight_gold"]} !important;
}}

[data-testid="stTabs"] [data-testid="stMarkdownContainer"] p,
[data-testid="stTabs"] [data-testid="stMarkdownContainer"] li {{
    font-size: 0.84rem !important;
    line-height: 1.54 !important;
    color: {p["text_primary"]} !important;
    max-width: 82ch;
}}

[data-testid="stTabs"] [data-testid="stMarkdownContainer"] hr {{
    border: 0 !important;
    border-top: 1px solid {p["border_subtle"]} !important;
    margin: 0.7rem 0 !important;
}}

/* ---- Prevent global card wrapper from showing a ghost box behind the fixed widget ---- */
[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-ask_ledger_fab),
[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-ask_ledger_panel),
.st-key-ask_ledger_fab [data-testid="stVerticalBlockBorderWrapper"],
.st-key-ask_ledger_panel [data-testid="stVerticalBlockBorderWrapper"] {{
    background: transparent !important;
    border: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
    min-height: 0 !important;
}}

/* ---- Also override the global card border when st.container(key="ask_ledger_fab") itself has border wrapper ---- */
.st-key-ask_ledger_fab[data-testid="stVerticalBlockBorderWrapper"] {{
    background: transparent !important;
    border: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
}}

/* ---- Floating Collapsible Ask Ledger Widget ---- */
.st-key-ask_ledger_fab {{
    position: fixed !important;
    left: auto !important;
    right: 24px !important;
    bottom: 68px !important;
    z-index: 1000 !important;
    width: fit-content !important;
    max-width: fit-content !important;
    background: transparent !important;
    padding: 0 !important;
    margin: 0 !important;
    display: flex !important;
    justify-content: flex-end !important;
    align-items: flex-end !important;
}}

.st-key-ask_ledger_fab > div,
.st-key-ask_ledger_fab [data-testid="stElementContainer"],
.st-key-ask_ledger_fab [data-testid="stButton"] {{
    width: auto !important;
    display: flex !important;
    justify-content: flex-end !important;
}}

.st-key-ask_ledger_fab button {{
    background-color: {p["bg_card"]} !important;
    color: {p["text_primary"]} !important;
    border: 1px solid {p["accent_primary"]} !important;
    border-radius: 999px !important;
    padding: 0.52rem 1.15rem !important;
    font-size: 0.80rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em !important;
    box-shadow: 0 8px 22px rgba(4, 28, 39, 0.62) !important;
    white-space: nowrap !important;
    width: auto !important;
}}

.st-key-ask_ledger_fab button:hover {{
    background-color: {p["accent_primary"]} !important;
    color: {p["bg_main"]} !important;
}}

.st-key-ask_ledger_panel {{
    position: fixed !important;
    left: auto !important;
    right: 24px !important;
    bottom: 68px !important;
    z-index: 1000 !important;
    width: min(420px, calc(100vw - 32px)) !important;
    max-width: calc(100vw - 32px) !important;
    max-height: min(560px, calc(100vh - 148px)) !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    background-color: {p["bg_section"]} !important;
    border: 1px solid rgba(41, 197, 207, 0.52) !important;
    border-radius: 12px !important;
    padding: 14px 16px 16px 16px !important;
    box-shadow: 0 14px 36px rgba(2, 12, 18, 0.75) !important;
    box-sizing: border-box !important;
}}

.st-key-ask_ledger_panel * {{
    box-sizing: border-box !important;
}}

.st-key-ask_ledger_panel > div,
.st-key-ask_ledger_panel .element-container,
.st-key-ask_ledger_panel [data-testid="stVerticalBlock"],
.st-key-ask_ledger_panel [data-testid="stHorizontalBlock"],
.st-key-ask_ledger_panel [data-testid="stForm"],
.st-key-ask_ledger_panel [data-testid="stElementContainer"],
.st-key-ask_ledger_panel [data-testid="stMarkdown"],
.st-key-ask_ledger_panel [data-testid="stMarkdownContainer"],
.st-key-ask_ledger_panel [data-testid="stButton"],
.st-key-ask_ledger_panel [data-testid="stExpander"] {{
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
}}

.st-key-ask_ledger_panel [data-testid="column"],
.st-key-ask_ledger_panel [data-testid="stColumn"] {{
    min-width: 0 !important;
    max-width: 100% !important;
}}

.st-key-ask_ledger_panel [data-testid="stForm"] {{
    border: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
}}

/* Hide Streamlit's inline "Press Enter to submit form" hint so it never overlaps typed text */
.st-key-ask_ledger_panel [data-testid="InputInstructions"] {{
    display: none !important;
}}

.st-key-ask_ledger_panel [data-testid="stHorizontalBlock"] {{
    align-items: center !important;
}}

.st-key-ask_ledger_panel input[type="text"] {{
    padding-right: 0.7rem !important;
    font-size: 0.80rem !important;
    height: 2.35rem !important;
}}

.ask-input-hint {{
    font-size: 0.67rem;
    color: {p["text_secondary"]};
    margin: -0.15rem 0 0.45rem 0.1rem;
    line-height: 1.3;
    opacity: 0.86;
}}

.st-key-ask_sug_toggle button {{
    background-color: rgba(4, 28, 39, 0.50) !important;
    border: 1px solid {p["border_subtle"]} !important;
    color: {p["accent_secondary"]} !important;
    font-weight: 600 !important;
    font-size: 0.75rem !important;
    padding: 0.36rem 0.65rem !important;
}}

.st-key-float_clear_ask button {{
    display: flex !important;
    justify-content: center !important;
    align-items: center !important;
    text-align: center !important;
    font-weight: 600 !important;
    background-color: rgba(4, 28, 39, 0.55) !important;
    border-color: rgba(240, 120, 106, 0.32) !important;
    color: {p["text_secondary"]} !important;
    margin-top: 0.2rem !important;
}}

.st-key-float_clear_ask button:hover {{
    border-color: {p["negative"]} !important;
    color: {p["negative"]} !important;
}}

.ask-msg-bot.ask-msg-latest {{
    border-left: 3px solid {p["accent_primary"]};
    background-color: rgba(4, 28, 39, 0.82);
}}

.st-key-ask_ledger_panel .ask-msg-user,
.st-key-ask_ledger_panel .ask-msg-bot {{
    max-width: 100% !important;
    width: auto !important;
}}

.st-key-ask_ledger_panel button {{
    border-radius: 7px !important;
    border-color: {p["border_subtle"]} !important;
    background-color: {p["bg_card"]} !important;
    color: {p["text_primary"]} !important;
    font-size: 0.76rem !important;
    text-align: left !important;
    padding: 0.36rem 0.62rem !important;
    white-space: normal !important;
    line-height: 1.32 !important;
}}

.st-key-ask_ledger_panel [data-testid="stFormSubmitButton"] button {{
    text-align: center !important;
    white-space: nowrap !important;
    font-weight: 600 !important;
    padding: 0.42rem 0.5rem !important;
}}

.st-key-ask_ledger_panel button:hover {{
    border-color: {p["accent_primary"]} !important;
    color: {p["accent_secondary"]} !important;
}}

.st-key-ask_panel_close button {{
    text-align: center !important;
    font-size: 1.08rem !important;
    font-weight: 700 !important;
    padding: 0.14rem 0.35rem !important;
    background-color: rgba(4, 28, 39, 0.55) !important;
    white-space: nowrap !important;
}}

.ask-panel-title {{
    font-family: {SERIF_STACK};
    font-size: 1.06rem;
    font-weight: 600;
    color: {p["text_primary"]};
    line-height: 1.2;
}}

.ask-panel-sub {{
    font-size: 0.69rem;
    color: {p["text_secondary"]};
    margin-top: 0.15rem;
    line-height: 1.3;
}}

.ask-panel-divider {{
    border-top: 1px solid {p["border_subtle"]};
    margin: 0.55rem 0;
}}

.ask-msg-user {{
    background-color: {p["bg_card"]};
    border: 1px solid {p["border_subtle"]};
    border-radius: 8px 8px 2px 8px;
    padding: 0.45rem 0.68rem;
    font-size: 0.78rem;
    font-weight: 600;
    color: {p["text_primary"]};
    margin: 0.45rem 0 0.28rem 1.2rem;
    line-height: 1.38;
    overflow-wrap: anywhere;
}}

.ask-msg-bot {{
    background-color: rgba(4, 28, 39, 0.68);
    border: 1px solid {p["border_subtle"]};
    border-left: 2.5px solid {p["accent_primary"]};
    border-radius: 2px 8px 8px 8px;
    padding: 0.58rem 0.74rem;
    font-size: 0.77rem;
    color: {p["text_primary"]};
    margin: 0 0 0.55rem 0;
    line-height: 1.44;
    overflow-wrap: anywhere;
    word-break: break-word;
}}

.ask-msg-bot strong {{ color: {p["accent_secondary"]}; }}

.ask-msg-bot code {{
    color: {p["accent_secondary"]};
    font-size: 0.70rem;
}}

.ask-meta {{
    font-size: 0.69rem;
    color: {p["text_secondary"]};
    line-height: 1.42;
    padding-top: 0.35rem;
    margin-top: 0.42rem;
    border-top: 1px solid rgba(131, 220, 224, 0.12);
    overflow-wrap: anywhere;
}}

.ask-meta strong {{
    color: {p["highlight_gold"]};
}}

.ask-meta code {{
    color: {p["accent_secondary"]};
    font-size: 0.66rem;
    word-break: break-word;
    overflow-wrap: anywhere;
}}

@media (max-width: 640px) {{
    .block-container {{
        padding-top: 4.0rem !important;
        padding-bottom: 7.2rem !important;
    }}
    .ledger-footer {{
        padding: 14px 16px 16px 16px;
        flex-direction: column;
        align-items: flex-start;
        gap: 6px;
    }}
    .st-key-ask_ledger_fab,
    .st-key-ask_ledger_panel {{
        right: 12px !important;
        bottom: 64px !important;
    }}
    .st-key-ask_ledger_panel {{
        max-height: calc(100vh - 136px) !important;
    }}
}}

/* ---- Laptop-width tightening ---- */
@media (max-width: 1180px) {{
    .block-container {{
        padding-top: 4.0rem !important;
        padding-left: 1.15rem !important;
        padding-right: 1.15rem !important;
    }}
    .ledger-hero-title {{ font-size: 1.62rem; }}
    .kpi-value {{ font-size: 1.52rem; }}
}}
</style>
"""
