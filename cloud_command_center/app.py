"""
Cloud Command Center — Real Cloud Provider Comparison & QoS Recommendation
===========================================================================
Streamlit multi-page dashboard for comparing AWS, Azure, and GCP.
"""

import os
import sys
from pathlib import Path

# Ensure the project root directory is on sys.path regardless of where streamlit is launched
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import pandas as pd
import plotly.express as px
from typing import Dict, Any, List

from cloud_command_center.config.settings import DEFAULT_QOS_WEIGHTS, DEFAULT_REGIONS
from cloud_command_center.providers.aws_provider import AWSProvider
from cloud_command_center.providers.azure_provider import AzureProvider
from cloud_command_center.providers.gcp_provider import GCPProvider
from cloud_command_center.pricing.pricing_collector import PricingCollector, COMPARABLE_TIERS, REGION_EQUIVALENCE
from cloud_command_center.database.db import DatabaseManager
from cloud_command_center.recommendation.qos_engine import QoSEngine
from cloud_command_center.recommendation.ranking import generate_recommendation_summary
from cloud_command_center.utils.data_validation import validate_weights

# ════════════════════════════════════════════════════════════════════
# Page Configuration
# ════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Cloud Command Center — Real Multi-Cloud Pricing",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Dark navy command center theme styling
st.markdown("""
<style>
[data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #0B1120 0%, #0F172A 100%);
    color: #E2E8F0;
}
[data-testid="stSidebar"] {
    background: #0F172A;
    border-right: 1px solid #1E293B;
}
.metric-card {
    background: linear-gradient(135deg, #1E293B 0%, #162032 100%);
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 16px;
    text-align: center;
}
.pricing-card {
    background: linear-gradient(135deg, #1E293B 0%, #111827 100%);
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 12px;
}
.price-value {
    font-size: 2rem;
    font-weight: 800;
    color: #10B981;
}
.price-unavail {
    font-size: 1.5rem;
    font-weight: 700;
    color: #F59E0B;
}
.badge-status {
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.8rem;
    font-weight: 600;
}
.badge-valid { background: #064E3B50; color: #6EE7B7; border: 1px solid #10B98160; }
.badge-auth { background: #78350F50; color: #FDE68A; border: 1px solid #F59E0B60; }
.badge-error { background: #7F1D1D50; color: #FCA5A5; border: 1px solid #EF444460; }
</style>
""", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# Initialize Session State & Database
# -----------------------------------------------------------------------------
if "db" not in st.session_state:
    st.session_state.db = DatabaseManager()

if "pricing_collector" not in st.session_state:
    st.session_state.pricing_collector = PricingCollector(st.session_state.db)

if "qos_weights" not in st.session_state:
    st.session_state.qos_weights = dict(DEFAULT_QOS_WEIGHTS)

# ════════════════════════════════════════════════════════════════════
# Sidebar Navigation (7 Pages)
# ════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ☁️ Cloud Command Center")
    st.caption("Real-Time Multi-Cloud Comparison & Pricing Engine")
    st.markdown("---")

    page = st.radio(
        "Navigation",
        [
            "1. Overview",
            "2. Cloud Providers",
            "3. Pricing Comparison",
            "4. Performance Monitoring",
            "5. QoS Recommendation",
            "6. Historical Analytics",
            "7. Settings",
        ],
        index=2,  # Default to Pricing Comparison
    )
    st.markdown("---")

    st.markdown("### ⚙️ Comparison Baseline")
    macro_reg = st.selectbox(
        "Geographic Region",
        options=list(REGION_EQUIVALENCE.keys()),
        format_func=lambda x: {"us-east": "US East", "us-west": "US West", "europe-west": "Europe West"}[x],
        index=0
    )

    st.markdown("---")
    st.markdown("### ⚖️ QoS Priorities")
    w_lat = st.slider("Latency (Weight)", 0.0, 1.0, float(st.session_state.qos_weights["latency"]), 0.05)
    w_avail = st.slider("Availability (Weight)", 0.0, 1.0, float(st.session_state.qos_weights["availability"]), 0.05)
    w_cost = st.slider("Cost (Weight)", 0.0, 1.0, float(st.session_state.qos_weights["cost"]), 0.05)
    w_rel = st.slider("Reliability (Weight)", 0.0, 1.0, float(st.session_state.qos_weights["reliability"]), 0.05)

    st.session_state.qos_weights = validate_weights({
        "latency": w_lat,
        "availability": w_avail,
        "cost": w_cost,
        "reliability": w_rel,
    })

# ════════════════════════════════════════════════════════════════════
# Page 1: Overview
# ════════════════════════════════════════════════════════════════════
if page == "1. Overview":
    st.markdown("# 🌐 Multi-Cloud Provider Command Center")
    st.markdown(
        "Objective comparison and QoS-based ranking across **Amazon Web Services (AWS)**, "
        "**Microsoft Azure**, and **Google Cloud Platform (GCP)**."
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h4 style="color:#94A3B8; margin:0;">TARGET CLOUDS</h4>
            <div style="font-size:2rem; font-weight:700; color:#38BDF8;">3</div>
            <div style="font-size:0.75rem; color:#64748B;">AWS, Azure, GCP</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="metric-card">
            <h4 style="color:#94A3B8; margin:0;">AZURE STATUS</h4>
            <div style="font-size:1.4rem; font-weight:700; color:#10B981;">CONNECTED</div>
            <div style="font-size:0.75rem; color:#64748B;">Retail Prices REST API (Live)</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div class="metric-card">
            <h4 style="color:#94A3B8; margin:0;">AWS STATUS</h4>
            <div style="font-size:1.4rem; font-weight:700; color:#F59E0B;">AUTH PENDING</div>
            <div style="font-size:0.75rem; color:#64748B;">Price List API / Index</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown("""
        <div class="metric-card">
            <h4 style="color:#94A3B8; margin:0;">GCP STATUS</h4>
            <div style="font-size:1.4rem; font-weight:700; color:#F59E0B;">AUTH PENDING</div>
            <div style="font-size:0.75rem; color:#64748B;">Billing Catalog API</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### 🔌 Real Cloud Connector Status")
    providers_db = st.session_state.db.get_all_providers()
    df_status = pd.DataFrame(providers_db)
    st.dataframe(df_status[["provider_id", "name", "status", "data_source", "error_details"]], use_container_width=True, hide_index=True)

# ════════════════════════════════════════════════════════════════════
# Page 2: Cloud Providers
# ════════════════════════════════════════════════════════════════════
elif page == "2. Cloud Providers":
    st.markdown("# ☁️ Cloud Provider Connectors")
    st.markdown("Real-time connector status, endpoints, and regional availability.")

    for pid, provider in st.session_state.pricing_collector.providers.items():
        summary = provider.get_status_summary()
        with st.expander(f"📌 {summary['name']} ({summary['provider_id'].upper()})", expanded=True):
            c1, c2 = st.columns([1, 2])
            with c1:
                st.markdown(f"**Integration Status:** `{summary['status'].upper()}`")
                st.markdown(f"**Data Source:** `{summary['data_source']}`")
                st.markdown(f"**Last Sync:** `{summary['last_updated'] or 'Never'}`")
            with c2:
                st.markdown(f"**Diagnostic Details:** {summary['error_details'] or 'Operational'}")
                st.markdown(f"**Supported Regions ({len(summary['available_regions'])}):** {', '.join(summary['available_regions'])}")

# ════════════════════════════════════════════════════════════════════
# Page 3: Pricing Comparison (Phase 2 Focus)
# ════════════════════════════════════════════════════════════════════
elif page == "3. Pricing Comparison":
    st.markdown("# 💰 Real Cloud Pricing Comparison")
    st.caption("Live, on-demand compute rates extracted directly from official cloud pricing APIs.")

    col_t1, col_t2 = st.columns([3, 1])
    with col_t1:
        tier_choice = st.selectbox(
            "Select Comparable Compute Specification Tier",
            options=list(COMPARABLE_TIERS.keys()),
            format_func=lambda k: COMPARABLE_TIERS[k]["label"],
            index=0
        )
    with col_t2:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        refresh = st.button("🔄 Query Live APIs", use_container_width=True, type="primary")

    tier_info = COMPARABLE_TIERS[tier_choice]

    with st.spinner("Querying cloud pricing APIs..."):
        pricing_records = st.session_state.pricing_collector.collect_comparable_pricing(
            tier_key=tier_choice,
            macro_region=macro_reg,
            operating_system="Linux"
        )

    st.markdown(f"### 📊 Benchmark Tier: `{tier_info['label']}` in `{macro_reg.upper()}`")

    # Render 3 comparison cards side-by-side
    cols = st.columns(3)
    chart_data = []

    for idx, rec in enumerate(pricing_records):
        with cols[idx]:
            if rec.data_status == "valid":
                badge = '<span class="badge-status badge-valid">● LIVE API DATA</span>'
                price_html = f'<div class="price-value">${rec.hourly_price:.4f} <span style="font-size:0.9rem; color:#94A3B8;">/ hour</span></div>'
                monthly_est = f"Est. Monthly: **${rec.hourly_price * 730:.2f}**"
                chart_data.append({"Provider": rec.provider.upper(), "Hourly Price ($)": rec.hourly_price, "Status": "Live"})
            elif rec.data_status == "auth_required":
                badge = '<span class="badge-status badge-auth">● AUTH REQUIRED</span>'
                price_html = '<div class="price-unavail">Pending Auth</div>'
                monthly_est = "Configure API Key in `.env` to enable"
            else:
                badge = '<span class="badge-status badge-error">● UNAVAILABLE</span>'
                price_html = '<div class="price-unavail">Unavailable</div>'
                monthly_est = "API returned no matching SKU"

            st.markdown(f"""
            <div class="pricing-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <h3 style="margin:0; color:#F8FAFC;">{rec.provider.upper()}</h3>
                    {badge}
                </div>
                <div style="color:#94A3B8; font-size:0.85rem; margin-bottom:12px;">
                    Instance: <strong style="color:#38BDF8;">{rec.instance_type}</strong> | Region: <code>{rec.region}</code>
                </div>
                {price_html}
                <div style="font-size:0.85rem; color:#CBD5E1; margin:8px 0;">{monthly_est}</div>
                <hr style="border-color:#334155; margin:12px 0;">
                <div style="font-size:0.75rem; color:#64748B;">
                    Specs: <strong>{rec.v_cpu} vCPU</strong> | <strong>{rec.memory_gb} GB RAM</strong> | {rec.operating_system}<br>
                    Source: {rec.source}<br>
                    Fetched: {rec.fetched_at or 'Just now'}
                </div>
            </div>
            """, unsafe_allow_html=True)

            if rec.error_message:
                st.caption(f"⚠️ {rec.error_message}")

    # Plot chart if we have valid rates
    if chart_data:
        st.markdown("### 📈 Live Hourly Price Comparison Chart")
        df_chart = pd.DataFrame(chart_data)
        fig = px.bar(
            df_chart,
            x="Provider",
            y="Hourly Price ($)",
            color="Provider",
            text="Hourly Price ($)",
            color_discrete_map={"AWS": "#F59E0B", "AZURE": "#0284C7", "GCP": "#10B981"},
            title=f"Hourly On-Demand Compute Price (USD) — {tier_info['label']}"
        )
        fig.update_layout(template="plotly_dark", plot_bgcolor="#0F172A", paper_bgcolor="#0F172A")
        fig.update_traces(texttemplate='$%{text:.4f}', textposition='outside')
        st.plotly_chart(fig, use_container_width=True)

    # Detailed table view
    st.markdown("### 📋 Normalized Pricing Dataset")
    df_table = pd.DataFrame([r.to_dict() for r in pricing_records])
    st.dataframe(
        df_table[["provider", "instance_type", "region", "v_cpu", "memory_gb", "hourly_price", "currency", "data_status", "source"]],
        use_container_width=True,
        hide_index=True
    )

# ════════════════════════════════════════════════════════════════════
# Page 4: Performance Monitoring
# ════════════════════════════════════════════════════════════════════
elif page == "4. Performance Monitoring":
    st.markdown("# ⚡ Live Performance Monitoring")
    st.caption("Real-time round-trip latency and availability probe measurements.")
    st.info("ℹ️ Latency probes will be connected in Phase 3. Pricing integration is active.")

# ════════════════════════════════════════════════════════════════════
# Page 5: QoS Recommendation
# ════════════════════════════════════════════════════════════════════
elif page == "5. QoS Recommendation":
    st.markdown("# 🎯 QoS-Aware Provider Recommendation Engine")
    st.caption("Multi-attribute utility calculation: Q = w_L*L + w_A*A + w_C*C + w_R*R")
    st.info("ℹ️ Full multi-attribute ranking across latency, uptime, and pricing will be finalized in Phase 4.")

# ════════════════════════════════════════════════════════════════════
# Page 6: Historical Analytics
# ════════════════════════════════════════════════════════════════════
elif page == "6. Historical Analytics":
    st.markdown("# 📈 Historical Pricing Snapshots & Recommendations")
    st.caption("Persistent SQLite storage records.")
    records = st.session_state.db.get_pricing_records()
    if records:
        st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)
    else:
        st.info("No historical pricing snapshots stored yet. Query pricing to populate.")

# ════════════════════════════════════════════════════════════════════
# Page 7: Settings
# ════════════════════════════════════════════════════════════════════
elif page == "7. Settings":
    st.markdown("# ⚙️ Platform Settings & Credentials")
    st.markdown("Configure environment variables for cloud provider APIs. Credentials are read from local environment or `.env` file.")

    st.markdown("""
    | Provider | Target API | Required Environment Variables | Status |
    | :--- | :--- | :--- | :--- |
    | **Azure** | Azure Retail Prices REST API | *None required for public rates* | ✅ Connected & Live |
    | **AWS** | AWS Price List Query API | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | """ + ("✅ Configured" if os.getenv("AWS_ACCESS_KEY_ID") else "⚠️ Optional (Awaiting Keys)") + """ |
    | **GCP** | Google Cloud Billing Catalog API | `GCP_API_KEY` or `GOOGLE_APPLICATION_CREDENTIALS` | """ + ("✅ Configured" if os.getenv("GCP_API_KEY") else "⚠️ Optional (Awaiting Keys)") + """ |
    """)
