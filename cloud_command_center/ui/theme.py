"""
UI Theme & Styling — Premium Dark Bento Control Room
====================================================
Exact visual design inspired by modern dark slate bento dashboards:
- Floating rounded canvas (#0E1626) with deep ambient shadow
- Dark navy/slate card tiles (#141D2E) with soft 18px rounded corners
- Vibrant accents: Electric Blue (#3B82F6), Radiant Cyan (#06B6D4),
  Neon Magenta (#D946EF), Emerald (#10B981), Glowing Coral (#F97316)
- Multi-segment progress strips and colored metric bullet items
- Smooth spline line charts with glowing gradient underfills
"""

import streamlit as st

def render_html(html_str: str):
    """Render custom HTML safely using st.html() or fallback."""
    if hasattr(st, "html"):
        st.html(html_str)
    else:
        st.markdown(html_str, unsafe_allow_html=True)

def inject_custom_theme():
    """Inject global CSS rules to apply the exact dark slate dashboard aesthetic."""
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    /* Global Body and Background */
    html, body, [class*="css"], [data-testid="stAppViewContainer"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        background-color: #080D18 !important;
        color: #F1F5F9;
    }

    /* Hide Streamlit Chrome */
    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { display: none; }
    footer { visibility: hidden; }

    /* Main Container Padding */
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
        padding-left: 2.5rem !important;
        padding-right: 2.5rem !important;
        max-width: 1320px !important;
        margin: 0 auto !important;
    }

    /* Floating Main Dashboard Canvas */
    .dashboard-canvas {
        background: #0E1626;
        border-radius: 28px;
        padding: 26px;
        box-shadow: 0 25px 70px rgba(0, 0, 0, 0.75), 0 0 1px 1px rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.04);
        margin-bottom: 24px;
    }

    /* Bento Card Tile */
    .dash-card {
        background: #141D2E;
        border-radius: 18px;
        padding: 20px 22px;
        border: 1px solid rgba(255, 255, 255, 0.04);
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
        height: 100%;
        min-height: 280px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-sizing: border-box;
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    .dash-card:hover {
        border-color: rgba(56, 189, 248, 0.2);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }

    /* Card Title & Header */
    .card-header-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 16px;
    }
    .card-title {
        font-size: 0.98rem;
        font-weight: 600;
        color: #F8FAFC;
        letter-spacing: -0.01em;
    }
    .card-subtitle {
        font-size: 0.75rem;
        color: #8A99AD;
        margin-top: 2px;
    }

    /* Top-Right Badge (e.g. ▲ 8.56% in emerald) */
    .badge-pill-green {
        background: rgba(16, 185, 129, 0.15);
        color: #10B981;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 14px;
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font-family: 'JetBrains Mono', monospace;
    }

    /* Multi-Segment Horizontal Progress Bar */
    .segmented-progress {
        display: flex;
        height: 12px;
        border-radius: 6px;
        overflow: hidden;
        background: #1A253A;
        margin-bottom: 18px;
        gap: 3px;
    }
    .seg-cyan {
        background: #06B6D4;
        height: 100%;
        border-radius: 4px;
    }
    .seg-blue {
        background: #3B82F6;
        height: 100%;
        border-radius: 4px;
    }
    .seg-magenta {
        background: #D946EF;
        height: 100%;
        border-radius: 4px;
    }
    .seg-orange {
        background: #F97316;
        height: 100%;
        border-radius: 4px;
    }

    /* Metric List Item with Colored Dot */
    .metric-item {
        margin-bottom: 12px;
    }
    .metric-item-label {
        font-size: 0.78rem;
        color: #8A99AD;
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 3px;
    }
    .metric-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
        display: inline-block;
    }
    .metric-item-value {
        font-family: 'Inter', sans-serif;
        font-size: 1.45rem;
        font-weight: 700;
        color: #F8FAFC;
        padding-left: 14px;
        line-height: 1.1;
    }
    .metric-item-sub {
        font-size: 0.72rem;
        color: #64748B;
        padding-left: 14px;
        margin-top: 2px;
    }

    /* Clean Streamlit Selectbox Overrides (Discreet Minimalist) */
    [data-baseweb="select"] > div {
        background-color: #141D2E !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #F8FAFC !important;
        border-radius: 10px !important;
        font-size: 0.85rem !important;
    }
    [data-baseweb="popover"], [data-baseweb="menu"] {
        background-color: #141D2E !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 10px !important;
    }
    [data-baseweb="menu"] li {
        color: #F8FAFC !important;
        font-size: 0.85rem !important;
    }
    [data-baseweb="menu"] li:hover {
        background-color: #1E293D !important;
    }

    /* Minimalist Top Control Bar */
    .top-control-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 20px;
        padding: 0 4px;
    }

    /* Subtle Expanders */
    [data-testid="stExpander"] {
        background-color: #0E1626 !important;
        border: 1px solid rgba(255, 255, 255, 0.05) !important;
        border-radius: 16px !important;
        margin-top: 16px !important;
    }
    </style>
    """, unsafe_allow_html=True)
