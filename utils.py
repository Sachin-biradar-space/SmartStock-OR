"""SmartStock OR - Premium SaaS UI Design System & Component Library.

Provides modern styling inspired by Linear, Stripe, and Vercel:
- Clean light theme (#F5F7FB background, #FFFFFF cards)
- Palette: Deep Navy (#172554), Royal Blue (#2563EB), Cyan (#06B6D4)
- Polished metric cards, status badges, top navigation bar, and Plotly templates
- Indian Rupee (INR - ₹) formatting using the Indian numbering system
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Dict, List, Optional

import plotly.graph_objects as go
import streamlit as st

# Premium SaaS Color Palette
PRIMARY_NAVY = "#172554"    # Deep Navy
SECONDARY_BLUE = "#2563EB"  # Royal Blue
ACCENT_CYAN = "#06B6D4"     # Vibrant Cyan
BG_PAGE = "#F5F7FB"         # Very Light Blue-Gray
CARD_BG = "#FFFFFF"         # Pure White Card
TEXT_MAIN = "#0F172A"       # Dark Slate (Headings/Body)
TEXT_MUTED = "#64748B"      # Slate Gray
BORDER_COLOR = "#E2E8F0"    # Subtle Border
BORDER_LIGHT = "#F1F5F9"    # Ultra-subtle divider
SUCCESS_EMERALD = "#10B981" # Emerald
WARNING_AMBER = "#F59E0B"   # Amber
DANGER_RED = "#EF4444"      # Red
INDIGO = "#6366F1"          # Indigo accent

# Backwards-compatible aliases
NAVY = PRIMARY_NAVY
BLUE = SECONDARY_BLUE
SKY = "#3B82F6"
LIGHT_BLUE = "#93C5FD"
BG_LIGHT = BG_PAGE
BORDER = BORDER_COLOR
AMBER = WARNING_AMBER
RED = DANGER_RED
GREEN = SUCCESS_EMERALD
TEXT_DARK = TEXT_MAIN


def format_inr(value: Optional[float | int], decimals: int = 2) -> str:
    """Format any numeric value into Indian Rupee representation (e.g. ₹1,50,000.00).

    Uses the Indian numbering system: Crores, Lakhs, Thousands, Hundreds.
    """
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "₹0.00"

    try:
        val = float(value)
    except (ValueError, TypeError):
        return "₹0.00"

    is_negative = val < 0
    val = abs(val)

    if decimals > 0:
        val_round = round(val, decimals)
        parts = f"{val_round:.{decimals}f}".split(".")
        int_part = parts[0]
        dec_part = "." + parts[1]
    else:
        int_part = str(int(round(val)))
        dec_part = ""

    if len(int_part) <= 3:
        formatted_int = int_part
    else:
        last_three = int_part[-3:]
        remaining = int_part[:-3]
        groups: List[str] = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        formatted_int = ",".join(groups) + "," + last_three

    prefix = "-₹" if is_negative else "₹"
    return f"{prefix}{formatted_int}{dec_part}"


def format_inr_compact(value: Optional[float | int]) -> str:
    """Format large currency values compactly into Lakhs (L) or Crores (Cr)."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "₹0"

    val = float(value)
    is_neg = val < 0
    val = abs(val)
    prefix = "-₹" if is_neg else "₹"

    if val >= 10_000_000:
        return f"{prefix}{val / 10_000_000:.2f} Cr"
    if val >= 100_000:
        return f"{prefix}{val / 100_000:.2f} Lakh"
    if val >= 1_000:
        return f"{prefix}{val / 1_000:.1f} K"
    return format_inr(val, decimals=2)


def reset_page_scroll() -> None:
    """Ensure the viewport scrolls to the top (0,0) when switching pages or actions."""
    st.html(
        """
        <script>
        (function() {
            try {
                var targets = [
                    window,
                    document.documentElement,
                    document.body,
                    document.querySelector('section.main'),
                    document.querySelector('[data-testid="stMain"]'),
                    document.querySelector('.stApp')
                ];
                targets.forEach(function(el) {
                    if (el && typeof el.scrollTo === 'function') {
                        el.scrollTo(0, 0);
                    }
                    if (el && typeof el.scrollTop !== 'undefined') {
                        el.scrollTop = 0;
                    }
                });
            } catch (err) {}
        })();
        </script>
        """
    )


def inject_custom_css() -> None:
    """Inject the complete modern SaaS design system into Streamlit."""
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

            :root {{
                --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                --font-mono: 'JetBrains Mono', monospace;
            }}

            html, body, [class*="css"] {{
                font-family: var(--font-sans);
            }}

            .stApp {{
                background-color: {BG_PAGE};
                color: {TEXT_MAIN};
            }}

            /* Main Content Container & Spacing (Prevents top clipping & horizontal overflow) */
            .block-container {{
                padding-top: 1.75rem !important;
                padding-bottom: 3rem !important;
                padding-left: 2rem !important;
                padding-right: 2rem !important;
                max-width: 100% !important;
            }}

            @media (max-width: 1366px) {{
                .block-container {{
                    padding-top: 1.25rem !important;
                    padding-left: 1.25rem !important;
                    padding-right: 1.25rem !important;
                }}
            }}

            /* Modern sleek scrollbars */
            ::-webkit-scrollbar {{
                width: 6px;
                height: 6px;
            }}
            ::-webkit-scrollbar-track {{
                background: {BG_PAGE};
            }}
            ::-webkit-scrollbar-thumb {{
                background: #CBD5E1;
                border-radius: 999px;
            }}
            ::-webkit-scrollbar-thumb:hover {{
                background: #94A3B8;
            }}

            /* Sidebar Transformation */
            section[data-testid="stSidebar"] {{
                background-color: #FFFFFF;
                border-right: 1px solid {BORDER_COLOR};
                box-shadow: 1px 0 3px rgba(15, 23, 42, 0.02);
            }}

            /* Sidebar Collapsible Drawer & Header */
            .saas-brand {{
                display: flex;
                align-items: center;
                gap: 0.65rem;
                padding: 0.25rem 0.15rem 0.85rem 0.15rem;
            }}
            .saas-brand-logo {{
                width: 36px;
                height: 36px;
                border-radius: 9px;
                background: linear-gradient(135deg, {PRIMARY_NAVY} 0%, {SECONDARY_BLUE} 100%);
                display: flex;
                align-items: center;
                justify-content: center;
                color: #FFFFFF;
                font-weight: 800;
                font-size: 1.15rem;
                box-shadow: 0 4px 10px rgba(37, 99, 235, 0.25);
                flex-shrink: 0;
            }}
            .saas-brand-text {{
                display: flex;
                flex-direction: column;
            }}
            .saas-brand-name {{
                font-size: 1.05rem;
                font-weight: 800;
                color: {PRIMARY_NAVY};
                letter-spacing: -0.02em;
                line-height: 1.15;
            }}
            .saas-brand-tag {{
                font-size: 0.68rem;
                font-weight: 600;
                color: {SECONDARY_BLUE};
                letter-spacing: 0.04em;
                text-transform: uppercase;
            }}

            .sidebar-active-badge {{
                background: #EFF6FF;
                color: #1E40AF;
                border: 1px solid #BFDBFE;
                border-radius: 8px;
                padding: 0.35rem 0.65rem;
                font-size: 0.76rem;
                font-weight: 600;
                margin-bottom: 0.75rem;
                display: flex;
                align-items: center;
                gap: 0.4rem;
            }}
            .sidebar-active-badge span.indicator {{
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background-color: {SUCCESS_EMERALD};
                display: inline-block;
                box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.25);
            }}

            /* Sidebar Navigation Section Labels */
            .sidebar-section-label {{
                font-size: 0.68rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: {TEXT_MUTED};
                padding: 0.75rem 0.25rem 0.35rem 0.25rem;
                margin-top: 0.5rem;
            }}

            /* Streamlit Radio Override for Sidebar Nav */
            div[data-testid="stSidebar"] div[data-testid="stRadio"] > div {{
                gap: 0.25rem;
            }}
            div[data-testid="stSidebar"] div[data-testid="stRadio"] label {{
                padding: 0.55rem 0.75rem;
                border-radius: 8px;
                font-size: 0.88rem;
                font-weight: 500;
                color: #334155;
                transition: all 0.15s ease;
                border: 1px solid transparent;
            }}
            div[data-testid="stSidebar"] div[data-testid="stRadio"] label:hover {{
                background-color: #F1F5F9;
                color: {PRIMARY_NAVY};
            }}

            /* Top Navigation Shell Bar */
            .top-shell-bar {{
                background-color: #FFFFFF;
                border: 1px solid {BORDER_COLOR};
                border-radius: 12px;
                padding: 0.75rem 1.25rem;
                margin-bottom: 1.5rem;
                display: flex;
                align-items: center;
                justify-content: space-between;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
            }}
            .top-left-crumbs {{
                display: flex;
                align-items: center;
                gap: 0.5rem;
                font-size: 0.82rem;
                color: {TEXT_MUTED};
            }}
            .top-crumb-active {{
                font-weight: 700;
                color: {PRIMARY_NAVY};
                font-size: 1.05rem;
            }}
            .top-crumb-divider {{
                color: #CBD5E1;
            }}
            .top-right-meta {{
                display: flex;
                align-items: center;
                gap: 0.75rem;
            }}
            .top-pill {{
                font-size: 0.76rem;
                font-weight: 600;
                padding: 0.3rem 0.7rem;
                border-radius: 999px;
                display: inline-flex;
                align-items: center;
                gap: 0.35rem;
                border: 1px solid transparent;
            }}
            .top-pill.live-db {{
                background-color: #ECFDF5;
                color: #065F46;
                border-color: #A7F3D0;
            }}
            .top-pill.catalog {{
                background-color: #EFF6FF;
                color: #1E40AF;
                border-color: #BFDBFE;
            }}
            .top-pill.avatar {{
                background-color: #F8FAFC;
                color: #1E293B;
                border-color: {BORDER_COLOR};
            }}
            .top-pulse-dot {{
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background-color: {SUCCESS_EMERALD};
                display: inline-block;
                box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.2);
            }}

            /* Hero Welcome Banner */
            .hero-welcome-banner {{
                background: linear-gradient(135deg, {PRIMARY_NAVY} 0%, #0F172A 50%, #1E3A8A 100%);
                border-radius: 16px;
                padding: 1.85rem 2.2rem;
                margin-bottom: 1.75rem;
                color: #FFFFFF;
                position: relative;
                overflow: hidden;
                box-shadow: 0 10px 30px -5px rgba(15, 23, 42, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.08);
            }}
            .hero-welcome-banner::after {{
                content: '';
                position: absolute;
                top: -60px;
                right: -60px;
                width: 220px;
                height: 220px;
                border-radius: 50%;
                background: radial-gradient(circle, rgba(6, 182, 212, 0.25) 0%, rgba(37, 99, 235, 0) 70%);
                pointer-events: none;
            }}
            .hero-eyebrow {{
                font-size: 0.74rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: {ACCENT_CYAN};
                margin-bottom: 0.4rem;
                display: flex;
                align-items: center;
                gap: 0.4rem;
            }}
            .hero-title {{
                font-size: 1.85rem;
                font-weight: 800;
                color: #FFFFFF;
                letter-spacing: -0.02em;
                margin: 0 0 0.45rem 0;
                line-height: 1.25;
            }}
            .hero-subtitle {{
                font-size: 0.96rem;
                color: #CBD5E1;
                margin: 0;
                max-width: 650px;
                line-height: 1.5;
            }}

            /* Modern SaaS KPI Cards */
            .saas-kpi-card {{
                background: {CARD_BG};
                border: 1px solid {BORDER_COLOR};
                border-radius: 14px;
                padding: 1.15rem 1.25rem;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03), 0 4px 12px rgba(15, 23, 42, 0.02);
                min-height: 146px;
                height: 100%;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                box-sizing: border-box;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
                position: relative;
                overflow: hidden;
            }}
            .saas-kpi-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 8px 20px rgba(15, 23, 42, 0.06);
            }}
            .saas-kpi-card.accent-navy {{ border-top: 3.5px solid {PRIMARY_NAVY}; }}
            .saas-kpi-card.accent-blue {{ border-top: 3.5px solid {SECONDARY_BLUE}; }}
            .saas-kpi-card.accent-cyan {{ border-top: 3.5px solid {ACCENT_CYAN}; }}
            .saas-kpi-card.accent-green {{ border-top: 3.5px solid {SUCCESS_EMERALD}; }}
            .saas-kpi-card.accent-amber {{ border-top: 3.5px solid {WARNING_AMBER}; }}
            .saas-kpi-card.accent-red {{ border-top: 3.5px solid {DANGER_RED}; }}

            .kpi-header-row {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                margin-bottom: 0.45rem;
                gap: 0.4rem;
            }}
            .kpi-title {{
                font-size: 0.73rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: {TEXT_MUTED};
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                line-height: 1.2;
            }}
            .kpi-icon-pill {{
                width: 30px;
                height: 30px;
                border-radius: 8px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 0.95rem;
                flex-shrink: 0;
            }}
            .kpi-icon-pill.blue {{ background: #EFF6FF; color: {SECONDARY_BLUE}; }}
            .kpi-icon-pill.green {{ background: #ECFDF5; color: {SUCCESS_EMERALD}; }}
            .kpi-icon-pill.amber {{ background: #FEF3C7; color: {WARNING_AMBER}; }}
            .kpi-icon-pill.cyan {{ background: #ECFEFF; color: {ACCENT_CYAN}; }}
            .kpi-icon-pill.navy {{ background: #F1F5F9; color: {PRIMARY_NAVY}; }}

            .kpi-number {{
                font-size: 1.65rem;
                font-weight: 800;
                color: {TEXT_MAIN};
                letter-spacing: -0.02em;
                line-height: 1.2;
                margin-top: 0.15rem;
                margin-bottom: 0.35rem;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }}
            .kpi-caption {{
                font-size: 0.77rem;
                color: #475569;
                line-height: 1.35;
            }}
                display: flex;
                align-items: center;
                gap: 0.35rem;
                line-height: 1.4;
            }}

            /* Modern White Surface Containers */
            .saas-card {{
                background: {CARD_BG};
                border: 1px solid {BORDER_COLOR};
                border-radius: 14px;
                padding: 1.35rem 1.5rem;
                margin-bottom: 1.35rem;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
            }}
            .saas-card-header {{
                font-size: 1.1rem;
                font-weight: 700;
                color: {PRIMARY_NAVY};
                margin-top: 0;
                margin-bottom: 0.4rem;
                letter-spacing: -0.01em;
            }}
            .saas-card-subtitle {{
                font-size: 0.86rem;
                color: {TEXT_MUTED};
                margin-bottom: 1rem;
            }}

            /* Status Badges */
            .saas-badge {{
                display: inline-flex;
                align-items: center;
                gap: 0.35rem;
                padding: 0.22rem 0.65rem;
                border-radius: 999px;
                font-size: 0.74rem;
                font-weight: 700;
                letter-spacing: 0.01em;
                border: 1px solid transparent;
            }}
            .saas-badge.healthy {{
                background-color: #ECFDF5;
                color: #065F46;
                border-color: #A7F3D0;
            }}
            .saas-badge.low {{
                background-color: #FEF3C7;
                color: #92400E;
                border-color: #FDE68A;
            }}
            .saas-badge.out {{
                background-color: #FEE2E2;
                color: #991B1B;
                border-color: #FECACA;
            }}
            .saas-badge.category {{
                background-color: #EFF6FF;
                color: {SECONDARY_BLUE};
                border-color: #DBEAFE;
            }}
            .saas-badge.optimal {{
                background-color: #F0FDF4;
                color: #166534;
                border-color: #BBF7D0;
            }}

            /* Step Cards (Dataset Import) */
            .step-container {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                gap: 1rem;
                margin-bottom: 1.5rem;
            }}
            .step-card {{
                background: #FFFFFF;
                border: 1px solid {BORDER_COLOR};
                border-radius: 12px;
                padding: 1rem 1.15rem;
                display: flex;
                align-items: center;
                gap: 0.85rem;
            }}
            .step-badge {{
                width: 32px;
                height: 32px;
                border-radius: 8px;
                background: #EFF6FF;
                color: {SECONDARY_BLUE};
                font-weight: 800;
                font-size: 0.85rem;
                display: flex;
                align-items: center;
                justify-content: center;
                flex-shrink: 0;
            }}
            .step-title {{
                font-size: 0.85rem;
                font-weight: 700;
                color: {PRIMARY_NAVY};
                margin-bottom: 0.15rem;
            }}
            .step-desc {{
                font-size: 0.75rem;
                color: {TEXT_MUTED};
            }}

            /* Quick Action Cards - Single Clickable Component */
            div[data-testid="column"]:has(.qa-action-card) {{
                display: flex;
                flex-direction: column;
            }}
            div[data-testid="column"]:has(.qa-action-card) div.stButton {{
                height: 100%;
            }}
            div[data-testid="column"]:has(.qa-action-card) div.stButton > button {{
                width: 100% !important;
                min-height: 144px !important;
                height: 100% !important;
                background: #FFFFFF !important;
                border: 1px solid {BORDER_COLOR} !important;
                border-radius: 14px !important;
                padding: 1.15rem 1.15rem !important;
                display: flex !important;
                flex-direction: column !important;
                justify-content: flex-start !important;
                align-items: flex-start !important;
                text-align: left !important;
                white-space: normal !important;
                word-break: break-word !important;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03), 0 2px 6px rgba(15, 23, 42, 0.02) !important;
                transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
                cursor: pointer !important;
                color: {PRIMARY_NAVY} !important;
            }}
            div[data-testid="column"]:has(.qa-action-card) div.stButton > button:hover {{
                border-color: {SECONDARY_BLUE} !important;
                background: #FAFCFF !important;
                box-shadow: 0 8px 24px rgba(37, 99, 235, 0.12), 0 2px 6px rgba(37, 99, 235, 0.06) !important;
                transform: translateY(-3px) !important;
            }}
            div[data-testid="column"]:has(.qa-action-card) div.stButton > button:active {{
                transform: translateY(-1px) !important;
            }}
            div[data-testid="column"]:has(.qa-action-card) div.stButton > button div {{
                width: 100%;
                text-align: left;
            }}
            div[data-testid="column"]:has(.qa-action-card) div.stButton > button p {{
                text-align: left !important;
                color: #475569 !important;
                font-size: 0.8rem !important;
                line-height: 1.4 !important;
                margin: 0 !important;
            }}
            div[data-testid="column"]:has(.qa-action-card) div.stButton > button p:first-child {{
                font-size: 1.02rem !important;
                font-weight: 700 !important;
                color: {PRIMARY_NAVY} !important;
                margin-bottom: 0.45rem !important;
                display: flex !important;
                align-items: center !important;
                gap: 0.4rem !important;
            }}

            /* Streamlit Button Styling Override (SaaS Royal Blue) */
            div.stButton > button[kind="primary"] {{
                background: linear-gradient(135deg, {SECONDARY_BLUE} 0%, #1D4ED8 100%);
                border: none;
                color: #FFFFFF;
                font-weight: 600;
                padding: 0.55rem 1.25rem;
                border-radius: 8px;
                font-size: 0.9rem;
                box-shadow: 0 2px 4px rgba(37, 99, 235, 0.2);
                transition: all 0.15s ease;
            }}
            div.stButton > button[kind="primary"]:hover {{
                background: linear-gradient(135deg, #1D4ED8 0%, {PRIMARY_NAVY} 100%);
                box-shadow: 0 4px 10px rgba(37, 99, 235, 0.35);
                transform: translateY(-1px);
            }}
            div.stButton > button:not([kind="primary"]) {{
                background: #FFFFFF;
                border: 1px solid {BORDER_COLOR};
                color: #334155;
                font-weight: 600;
                border-radius: 8px;
                font-size: 0.88rem;
                transition: all 0.15s ease;
            }}
            div.stButton > button:not([kind="primary"]):hover {{
                border-color: #94A3B8;
                background-color: #F8FAFC;
                color: {PRIMARY_NAVY};
            }}

            /* Mathematical Cards */
            .math-spec-card {{
                background: #FFFFFF;
                border: 1px solid {BORDER_COLOR};
                border-left: 4px solid {SECONDARY_BLUE};
                border-radius: 10px;
                padding: 1rem 1.25rem;
                margin-bottom: 0.85rem;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.02);
            }}
            .math-spec-header {{
                font-size: 0.92rem;
                font-weight: 700;
                color: {PRIMARY_NAVY};
                margin-bottom: 0.35rem;
                display: flex;
                align-items: center;
                justify-content: space-between;
            }}

            /* Clean Empty State */
            .saas-empty-state {{
                background: #FFFFFF;
                border: 2px dashed #CBD5E1;
                border-radius: 16px;
                padding: 2.75rem 2rem;
                text-align: center;
                margin: 1.5rem 0;
            }}
            .saas-empty-icon {{
                font-size: 3rem;
                margin-bottom: 0.75rem;
                display: inline-block;
            }}
            .saas-empty-title {{
                font-size: 1.35rem;
                font-weight: 800;
                color: {PRIMARY_NAVY};
                margin-bottom: 0.5rem;
            }}
            .saas-empty-desc {{
                font-size: 0.94rem;
                color: {TEXT_MUTED};
                max-width: 580px;
                margin: 0 auto 1.5rem auto;
                line-height: 1.55;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_topbar(
    current_page: str,
    section: str = "Overview",
    product_count: int = 0,
) -> None:
    """Render the top navigation bar with live status indicators."""
    date_str = datetime.now().strftime("%a, %d %b %Y")
    status_class = "catalog" if product_count > 0 else "live-db"
    cat_text = f"📦 {product_count} SKUs in Catalog" if product_count > 0 else "⚠️ Empty Catalog"

    st.markdown(
        f"""
        <div class="top-shell-bar">
            <div class="top-left-crumbs">
                <span>{section}</span>
                <span class="top-crumb-divider">/</span>
                <span class="top-crumb-active">{current_page}</span>
            </div>
            <div class="top-right-meta">
                <span class="top-pill live-db">
                    <span class="top-pulse-dot"></span>
                    <span>SQLite Active</span>
                </span>
                <span class="top-pill {status_class}">
                    <span>{cat_text}</span>
                </span>
                <span class="top-pill avatar">
                    <span>🗓️ {date_str}</span>
                </span>
                <span class="top-pill avatar">
                    <span>👤 Faculty Demo • OR Analyst</span>
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero_banner(
    title: str = "Good Morning, Welcome to SmartStock OR",
    subtitle: str = "Optimize purchasing decisions. Maximize inventory profitability.",
    eyebrow: str = "⚡ OPERATIONS RESEARCH • INTEGER LINEAR PROGRAMMING",
) -> None:
    """Render the top hero welcome banner on the Dashboard."""
    st.markdown(
        f"""
        <div class="hero-welcome-banner">
            <div class="hero-eyebrow">{eyebrow}</div>
            <h1 class="hero-title">{title}</h1>
            <p class="hero-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    icon: str = "📊",
    accent: str = "blue",
) -> None:
    """Render a modern SaaS KPI card with icon pill, value, and accent border."""
    icon_class = accent if accent in ("blue", "green", "amber", "cyan", "navy") else "blue"
    accent_class = f"accent-{accent}" if accent else "accent-blue"

    st.markdown(
        f"""
        <div class="saas-kpi-card {accent_class}">
            <div>
                <div class="kpi-header-row">
                    <span class="kpi-title">{label}</span>
                    <span class="kpi-icon-pill {icon_class}">{icon}</span>
                </div>
                <div class="kpi-number">{value}</div>
            </div>
            <div class="kpi-caption">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str = "") -> None:
    """Render a clean SaaS section header."""
    sub_html = f'<div style="font-size: 0.88rem; color: {TEXT_MUTED}; margin-top: 0.2rem;">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div style="margin-top: 1.35rem; margin-bottom: 0.85rem;">
            <div style="font-size: 1.18rem; font-weight: 800; color: {PRIMARY_NAVY}; letter-spacing: -0.01em;">{title}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, caption: str) -> None:
    """Render page title banner."""
    st.markdown(
        f"""
        <div style="margin-bottom: 1.25rem;">
            <div style="font-size: 1.65rem; font-weight: 800; color: {PRIMARY_NAVY}; letter-spacing: -0.02em;">{title}</div>
            <div style="font-size: 0.92rem; color: {TEXT_MUTED}; margin-top: 0.25rem;">{caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge(status: str) -> str:
    """Return inline HTML for status badges."""
    low_s = status.lower()
    if "out" in low_s or "danger" in low_s or "fail" in low_s:
        return f'<span class="saas-badge out">🔴 {status}</span>'
    elif "low" in low_s or "warn" in low_s:
        return f'<span class="saas-badge low">🟠 {status}</span>'
    elif "optimal" in low_s or "success" in low_s:
        return f'<span class="saas-badge optimal">✅ {status}</span>'
    else:
        return f'<span class="saas-badge healthy">🟢 {status}</span>'


def render_empty_state(
    title: str = "No Products in Database",
    message: str = (
        "Your SmartStock OR database is clean and ready. "
        "Import the official 25-product Indian inventory dataset or register items manually."
    ),
) -> None:
    """Render a clean modern SaaS empty-state card."""
    st.markdown(
        f"""
        <div class="saas-empty-state">
            <div class="saas-empty-icon">📦</div>
            <div class="saas-empty-title">{title}</div>
            <div class="saas-empty-desc">{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def base_chart_layout(title: str, height: int = 370) -> Dict[str, Any]:
    """Standardized Plotly styling matching the professional SaaS light theme."""
    return {
        "title": {
            "text": f"<b>{title}</b>",
            "font": {"size": 13, "color": PRIMARY_NAVY, "family": "Plus Jakarta Sans, Inter, sans-serif"},
            "x": 0.02,
            "y": 0.96,
        },
        "plot_bgcolor": "#FFFFFF",
        "paper_bgcolor": "#FFFFFF",
        "font": {"color": "#334155", "size": 11, "family": "Plus Jakarta Sans, Inter, sans-serif"},
        "height": height,
        "margin": {"l": 45, "r": 25, "t": 60, "b": 45},
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
            "font": {"size": 11},
        },
        "xaxis": {
            "gridcolor": "#F1F5F9",
            "linecolor": BORDER_COLOR,
            "tickfont": {"size": 10, "color": "#64748B"},
        },
        "yaxis": {
            "gridcolor": "#F1F5F9",
            "linecolor": BORDER_COLOR,
            "tickfont": {"size": 10, "color": "#64748B"},
        },
    }
