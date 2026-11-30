"""
UI Theme & Custom Styling
=========================
Custom CSS injection for high-density "FinOps & Cloud QoS Control Room" design:
- Deep obsidian backdrop (#0B0F19)
- Elevated glassmorphic slate cards (#111827 with 1px solid rgba(255, 255, 255, 0.08))
- Clean typography: Inter for prose, JetBrains Mono for SKUs, numbers, and code
- Semantic glowing badges and compact status pills
- Streamlit default chrome removal (header, hamburger menu, footer padding)
"""

import streamlit as st

def render_html(html_str: str):
    """
    Render custom HTML safely using st.html() when available,
    falling back to st.markdown(html_str, unsafe_allow_html=True) on older Streamlit versions.
    Ensures raw HTML is never shown as escaped text.
    """
    if hasattr(st, "html"):
        st.html(html_str)
    else:
        st.markdown(html_str, unsafe_allow_html=True)

def inject_custom_theme():
    """Inject global CSS rules to apply custom FinOps control room theme."""
    render_html("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    /* Global Streamlit Overrides */
    html, body, [class*="css"], [data-testid="stAppViewContainer"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        background-color: #0B0F19 !important;
        color: #F1F5F9;
    }

    /* Hide Streamlit Header & Footer */
    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { display: none; }
    footer { visibility: hidden; }

    /* Main Container Padding */
    .block-container {
        padding-top: 1.25rem !important;
        padding-bottom: 2rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 100% !important;
    }

    /* Top Command Header */
    .cmd-header {
        background: linear-gradient(180deg, rgba(17, 24, 39, 0.85) 0%, rgba(15, 23, 42, 0.95) 100%);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 16px 24px;
        margin-bottom: 16px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.5);
    }
    .cmd-title {
        font-size: 1.35rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #F8FAFC;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .cmd-subtitle {
        font-size: 0.8rem;
        color: #94A3B8;
        font-family: 'JetBrains Mono', monospace;
        letter-spacing: 0.02em;
        margin-top: 2px;
    }

    /* Bento Grid Glass Cards */
    .bento-card {
        background: #111827;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
        height: 100%;
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .bento-card:hover {
        border-color: rgba(56, 189, 248, 0.3);
    }

    /* KPI Metric Cards */
    .kpi-card {
        background: linear-gradient(135deg, #111827 0%, #0F172A 100%);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 12px;
        padding: 16px 20px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    }
    .kpi-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94A3B8;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.85rem;
        font-weight: 700;
        color: #F8FAFC;
        line-height: 1.1;
    }
    .kpi-sub {
        font-size: 0.75rem;
        color: #64748B;
        margin-top: 4px;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    /* Semantic Status Badges */
    .badge-simulated {
        background: rgba(168, 85, 247, 0.15);
        color: #C084FC;
        border: 1px solid rgba(168, 85, 247, 0.35);
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .badge-live {
        background: rgba(16, 185, 129, 0.12);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.3);
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .badge-auth {
        background: rgba(245, 158, 11, 0.12);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.3);
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .badge-error {
        background: rgba(244, 63, 94, 0.12);
        color: #FB7185;
        border: 1px solid rgba(244, 63, 94, 0.3);
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }

    /* Mono Price Displays */
    .price-mono {
        font-family: 'JetBrains Mono', monospace;
        font-size: 2.2rem;
        font-weight: 700;
        color: #38BDF8;
        line-height: 1.1;
    }
    .price-unit {
        font-size: 0.85rem;
        color: #94A3B8;
        font-weight: 400;
    }
    .sku-tag {
        font-family: 'JetBrains Mono', monospace;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 3px 8px;
        border-radius: 6px;
        color: #E2E8F0;
        font-size: 0.8rem;
    }

    /* Custom Streamlit Tabs Override */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #0F172A;
        padding: 6px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.06);
    }
    .stTabs [data-baseweb="tab"] {
        height: 38px;
        border-radius: 8px;
        color: #94A3B8 !important;
        font-weight: 600;
        font-size: 0.85rem;
        padding: 0 18px;
        border: none !important;
        background-color: transparent !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1E293B !important;
        color: #38BDF8 !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
    }

    /* Custom Button Overrides */
    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.85rem;
        padding: 6px 16px;
        transition: all 0.15s ease;
    }
    </style>
    """)
