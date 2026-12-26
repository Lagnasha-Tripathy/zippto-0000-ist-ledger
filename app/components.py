"""Reusable HTML/SVG components and formatters for The 00:00 IST Ledger."""

from __future__ import annotations

import html
from typing import Iterable

import streamlit as st


def fmt_inr(value: float, decimals: int = 2, signed: bool = False) -> str:
    sign = "−" if value < 0 else ("+" if signed and value > 0 else "")
    return f"{sign}₹{abs(value):,.{decimals}f}"


def fmt_inr_compact(value: float, signed: bool = False) -> str:
    sign = "−" if value < 0 else ("+" if signed and value > 0 else "")
    av = abs(value)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    if av >= 1e3:
        return f"{sign}₹{av / 1e3:.1f} K"
    return f"{sign}₹{av:,.0f}"


def fmt_pct(value: float, decimals: int = 2, signed: bool = False) -> str:
    sign = "−" if value < 0 else ("+" if signed and value > 0 else "")
    return f"{sign}{abs(value):.{decimals}f}%"


def fmt_p_value(p: float) -> str:
    return f"{p:.2e}" if p < 1e-4 else f"{p:.4f}"


def night_owl_emblem_svg(size: int = 42) -> str:
    """Minimal geometric 00:00 IST Night Owl clock emblem (pure SVG, zero glow)."""
    return (
        f'<svg class="ledger-emblem" width="{size}" height="{size}" viewBox="0 0 48 48" '
        f'fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="00:00 IST emblem">'
        '<circle cx="24" cy="24" r="21" stroke="#29C5CF" stroke-opacity="0.7" stroke-width="1.4"/>'
        '<path d="M12.5 29.5 A12.8 12.8 0 0 1 35.5 29.5" stroke="#83DCE0" stroke-opacity="0.28" stroke-width="1"/>'
        '<line x1="24" y1="5.5" x2="24" y2="9" stroke="#E8BC83" stroke-width="1.6"/>'
        '<line x1="24" y1="39" x2="24" y2="42.5" stroke="#91ABB5" stroke-opacity="0.55" stroke-width="1.2"/>'
        '<line x1="5.5" y1="24" x2="9" y2="24" stroke="#91ABB5" stroke-opacity="0.55" stroke-width="1.2"/>'
        '<line x1="39" y1="24" x2="42.5" y2="24" stroke="#91ABB5" stroke-opacity="0.55" stroke-width="1.2"/>'
        '<path d="M16.5 18 L24 11.5 L31.5 18" stroke="#83DCE0" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="19" cy="21" r="1.7" fill="#E8BC83"/>'
        '<circle cx="29" cy="21" r="1.7" fill="#E8BC83"/>'
        '<line x1="24" y1="24" x2="24" y2="11.8" stroke="#F1F5F4" stroke-width="1.8" stroke-linecap="round"/>'
        '<circle cx="24" cy="24" r="2" fill="#29C5CF"/>'
        '</svg>'
    )


def skyline_and_contours_svg() -> str:
    """Subtle original midnight skyline silhouette + faint ocean contour lines."""
    return (
        '<svg class="ledger-hero-art" viewBox="0 0 1200 180" preserveAspectRatio="xMaxYMax slice" '
        'fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<path d="M460,152 C620,126 760,164 930,136 C1040,118 1125,134 1200,122" '
        'stroke="#29C5CF" stroke-opacity="0.11" stroke-width="1"/>'
        '<path d="M520,166 C670,144 820,174 980,150 C1070,136 1140,148 1200,138" '
        'stroke="#83DCE0" stroke-opacity="0.09" stroke-width="1"/>'
        '<path d="M680,180 L680,142 L706,142 L706,126 L732,126 L732,148 L754,148 L754,114 '
        'L778,114 L778,140 L800,140 L800,98 L808,98 L808,88 L818,88 L818,98 L826,98 L826,140 '
        'L850,140 L850,122 L878,122 L878,146 L904,146 L904,106 L934,106 L934,132 L958,132 '
        'L958,82 L976,82 L976,72 L982,72 L982,82 L994,82 L994,136 L1022,136 L1022,116 '
        'L1048,116 L1048,144 L1072,144 L1072,100 L1100,100 L1100,128 L1128,128 L1128,94 '
        'L1158,94 L1158,136 L1182,136 L1182,118 L1200,118 L1200,180 Z" '
        'fill="#041C27" fill-opacity="0.52"/>'
        '<rect x="810" y="108" width="2.5" height="2.5" fill="#E8BC83" fill-opacity="0.32"/>'
        '<rect x="816" y="118" width="2.5" height="2.5" fill="#83DCE0" fill-opacity="0.22"/>'
        '<rect x="968" y="96" width="2.5" height="2.5" fill="#E8BC83" fill-opacity="0.28"/>'
        '<rect x="976" y="108" width="2.5" height="2.5" fill="#83DCE0" fill-opacity="0.22"/>'
        '<rect x="1084" y="112" width="2.5" height="2.5" fill="#83DCE0" fill-opacity="0.24"/>'
        '<rect x="1142" y="108" width="2.5" height="2.5" fill="#E8BC83" fill-opacity="0.25"/>'
        '</svg>'
    )


def render_hero(title: str, subtitle: str, pills: Iterable[tuple[str, str]]) -> None:
    pill_html = "".join(
        f'<span class="ledger-pill {html.escape(cls)}">{html.escape(label)}</span>'
        for label, cls in pills
    )
    st.markdown(
        f"""
        <div class="ledger-hero">
            {skyline_and_contours_svg()}
            <div class="ledger-hero-inner">
                <div>
                    <div class="ledger-brand-row">
                        {night_owl_emblem_svg(42)}
                        <div>
                            <div class="ledger-hero-eyebrow">Zippto Night Owl · Financial &amp; Experiment Intelligence</div>
                            <div class="ledger-hero-title">{html.escape(title)}</div>
                        </div>
                    </div>
                    <p class="ledger-hero-subtitle">{html.escape(subtitle)}</p>
                    <div class="ledger-hero-meta">{pill_html}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_strip(cards: list[dict[str, str]]) -> None:
    """Render a responsive CSS-grid row of primary KPI cards (4-up -> 2x2 -> 1-col)."""
    items = []
    for c in cards:
        tone = c.get("tone", "default")
        card_cls = {
            "negative": "kpi-card kpi-card-negative",
            "gold": "kpi-card kpi-card-gold",
        }.get(tone, "kpi-card")
        val_cls = {
            "negative": "kpi-value kpi-value-negative",
            "gold": "kpi-value kpi-value-gold",
            "teal": "kpi-value kpi-value-teal",
        }.get(tone, "kpi-value")
        items.append(
            f'<div class="{card_cls}">'
            f'<div class="kpi-label">{html.escape(c["label"])}</div>'
            f'<div class="{val_cls}">{html.escape(c["value"])}</div>'
            f'<div class="kpi-sub">{html.escape(c["sub"])}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="kpi-grid">{"".join(items)}</div>', unsafe_allow_html=True)


def render_micro_strip(cards: list[dict[str, str]]) -> None:
    """Render secondary KPIs inside the analytical section they belong to."""
    tone_map = {
        "negative": "neg-text",
        "gold": "gold-text",
        "teal": "pos-text",
        "default": "",
    }
    items = []
    for c in cards:
        vcls = tone_map.get(c.get("tone", "default"), "")
        items.append(
            f'<div class="micro-card">'
            f'<div class="micro-label">{html.escape(c["label"])}</div>'
            f'<div class="micro-value {vcls}">{html.escape(c["value"])}</div>'
            f'<div class="micro-sub">{html.escape(c["sub"])}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="micro-grid">{"".join(items)}</div>', unsafe_allow_html=True)


def render_section_header(title: str, kicker: str) -> None:
    st.markdown(
        f"""
        <div class="section-header">
            <h2 class="section-title">{html.escape(title)}</h2>
            <span class="section-kicker">{html.escape(kicker)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_scope_banner(heading: str, body: str) -> None:
    st.markdown(
        f"""
        <div class="scope-banner">
            <strong>{html.escape(heading)}:</strong> {html.escape(body)}
        </div>
        """,
        unsafe_allow_html=True,
    )
