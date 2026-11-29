"""
Cloud Command Center — Real Cloud Provider Comparison & QoS Recommendation
===========================================================================
Streamlit multi-page dashboard for comparing AWS, Azure, and GCP.
"""

import os
import streamlit as st
import pandas as pd
from typing import Dict, Any, List

from cloud_command_center.config.settings import DEFAULT_QOS_WEIGHTS, DEFAULT_REGIONS
from cloud_command_center.providers.aws_provider import AWSProvider
from cloud_command_center.providers.azure_provider import AzureProvider
from cloud_command_center.providers.gcp_provider import GCPProvider
from cloud_command_center.database.db import DatabaseManager
from cloud_command_center.recommendation.qos_engine import QoSEngine
from cloud_command_center.recommendation.ranking import generate_recommendation_summary
from cloud_command_center.utils.data_validation import validate_weights

# ════════════════════════════════════════════════════════════════════
# Page Configuration
# ════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Cloud Command Center — Multi-Cloud QoS",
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
.badge-status {
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 0.8rem;
    font-weight: 600;
}
.badge-disconnected { background: #7F1D1D40; color: #FCA5A5; border: 1px solid #EF444460; }
.badge-pending { background: #78350F40; color: #FDE68A; border: 1px solid #F59E0B60; }
.badge-connected { background: #064E3B40; color: #6EE7B7; border: 1px solid #10B98160; }
</style>
""", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# Initialize Session State & Database
# -----------------------------------------------------------------------------
if "db" not in st.session_state:
    st.session_state.db = DatabaseManager()

if "providers" not in st.session_state:
    st.session_state.providers = {
        "aws": AWSProvider(),
        "azure": AzureProvider(),
        "gcp": GCPProvider(),
    }

if "qos_weights" not in st.session_state:
    st.session_state.qos_weights = dict(DEFAULT_QOS_WEIGHTS)

# ════════════════════════════════════════════════════════════════════
# Sidebar Navigation (7 Prepared Pages)
# ════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ☁️ Cloud Command Center")
    st.caption("Real-Time Multi-Cloud Comparison & QoS Recommendation")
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
        index=0,
    )
    st.markdown("---")

    st.markdown("### ⚙️ Comparison Baseline")
    comp_region = st.selectbox("Benchmark Region", ["US East / Central", "US West", "Europe West"], index=0)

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
            <h4 style="color:#94A3B8; margin:0;">ACTIVE CONNECTORS</h4>
            <div style="font-size:2rem; font-weight:700; color:#F59E0B;">0 / 3</div>
            <div style="font-size:0.75rem; color:#64748B;">Phase 1: Skeletons Ready</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div class="metric-card">
            <h4 style="color:#94A3B8; margin:0;">QoS FORMULA</h4>
            <div style="font-size:1.4rem; font-weight:700; color:#10B981;">Q = Σ wᵢ qᵢ</div>
            <div style="font-size:0.75rem; color:#64748B;">Weights Sum = 1.00</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown("""
        <div class="metric-card">
            <h4 style="color:#94A3B8; margin:0;">DATABASE STORAGE</h4>
            <div style="font-size:1.4rem; font-weight:700; color:#A78BFA;">SQLite</div>
            <div style="font-size:0.75rem; color:#64748B;">Snapshots & History</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### 🔌 Real Cloud Connector Status")
    providers_db = st.session_state.db.get_all_providers()
    df_status = pd.DataFrame(providers_db)
    st.dataframe(df_status[["provider_id", "name", "status", "data_source", "error_details"]], use_container_width=True, hide_index=True)

    st.info(
        "ℹ️ **Phase 1 Status:** Provider connectors are initialized in interface skeleton mode. "
        "No live provider data is simulated or fabricated. Missing endpoints will remain explicitly "
        "unranked until live APIs are connected in Phase 2."
    )

# ════════════════════════════════════════════════════════════════════
# Page 2: Cloud Providers
# ════════════════════════════════════════════════════════════════════
elif page == "2. Cloud Providers":
    st.markdown("# ☁️ Cloud Provider Connectors")
    st.markdown("Status and regional availability of integrated cloud providers.")

    for pid, provider in st.session_state.providers.items():
        summary = provider.get_status_summary()
        with st.expander(f"📌 {summary['name']} ({summary['provider_id'].upper()})", expanded=True):
            c1, c2 = st.columns([1, 2])
            with c1:
                st.markdown(f"**Integration Status:** `{summary['status'].upper()}`")
                st.markdown(f"**Data Source:** `{summary['data_source']}`")
                st.markdown(f"**Last Sync:** `{summary['last_updated'] or 'Never'}`")
            with c2:
                st.markdown(f"**Diagnostic Details:** {summary['error_details']}")
                st.markdown(f"**Supported Regions ({len(summary['available_regions'])}):** {', '.join(summary['available_regions'])}")

# ════════════════════════════════════════════════════════════════════
# Page 3: Pricing Comparison
# ════════════════════════════════════════════════════════════════════
elif page == "3. Pricing Comparison":
    st.markdown("# 💰 Real Cloud Pricing Comparison")
    st.caption("Normalized instance cost across AWS, Azure, and GCP.")
    st.warning("⚠️ **Awaiting Real API Integration:** Live pricing queries (AWS Price List API, Azure Retail Prices API, GCP Billing Catalog) will be connected in Phase 2. No placeholder prices are rendered.")

# ════════════════════════════════════════════════════════════════════
# Page 4: Performance Monitoring
# ════════════════════════════════════════════════════════════════════
elif page == "4. Performance Monitoring":
    st.markdown("# ⚡ Live Performance Monitoring")
    st.caption("Real-time round-trip latency and availability probe measurements.")
    st.warning("⚠️ **Awaiting Live Probes:** Real-time latency ping and HTTP SLA monitoring collectors are structured. Active measurement pipelines will execute in Phase 2.")

# ════════════════════════════════════════════════════════════════════
# Page 5: QoS Recommendation
# ════════════════════════════════════════════════════════════════════
elif page == "5. QoS Recommendation":
    st.markdown("# 🎯 QoS-Aware Provider Recommendation Engine")
    st.caption("Multi-attribute utility calculation: Q = w_L*L + w_A*A + w_C*C + w_R*R")

    engine = QoSEngine(weights=st.session_state.qos_weights)
    # Gather live data (currently skeletons with no fabricated numbers)
    raw_data = [
        {"provider_id": "aws", "name": "Amazon Web Services", "region": DEFAULT_REGIONS["aws"], "metrics": {}},
        {"provider_id": "azure", "name": "Microsoft Azure", "region": DEFAULT_REGIONS["azure"], "metrics": {}},
        {"provider_id": "gcp", "name": "Google Cloud Platform", "region": DEFAULT_REGIONS["gcp"], "metrics": {}},
    ]
    results = engine.evaluate_providers(raw_data)
    summary = generate_recommendation_summary(results, engine.weights)

    st.markdown(f"""
    <div style="background:#1E293B; border:1px solid #334155; border-radius:10px; padding:18px; margin-bottom:16px;">
        <h4 style="color:#38BDF8; margin-top:0;">Recommendation Status</h4>
        <p style="color:#CBD5E1;">{summary['explanation']}</p>
    </div>
    """, unsafe_allow_html=True)

    df_eval = pd.DataFrame([
        {
            "Provider": r.name,
            "Region": r.region,
            "Aggregate Score": r.aggregate_score,
            "Eligible": "✅ Yes" if r.is_eligible else "❌ Excluded",
            "Status / Reason": r.status_message,
        }
        for r in results
    ])
    st.dataframe(df_eval, use_container_width=True, hide_index=True)

# ════════════════════════════════════════════════════════════════════
# Page 6: Historical Analytics
# ════════════════════════════════════════════════════════════════════
elif page == "6. Historical Analytics":
    st.markdown("# 📈 Historical Recommendation Audit Trail")
    st.caption("Audit log of past QoS evaluations stored in SQLite database.")
    history = st.session_state.db.get_recommendation_history()
    if history:
        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
    else:
        st.info("No recommendation history recorded yet. History records will populate once live provider comparisons are executed.")

# ════════════════════════════════════════════════════════════════════
# Page 7: Settings
# ════════════════════════════════════════════════════════════════════
elif page == "7. Settings":
    st.markdown("# ⚙️ Platform Settings & Credentials")
    st.markdown("Configure environment variables for cloud provider APIs. Credentials are read from local environment or `.env` file.")

    st.markdown("""
    | Provider | Required Environment Variables | Status |
    | :--- | :--- | :--- |
    | **AWS** | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | """ + ("✅ Set" if os.getenv("AWS_ACCESS_KEY_ID") else "❌ Unset") + """ |
    | **Azure** | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID` | """ + ("✅ Set" if os.getenv("AZURE_CLIENT_ID") else "❌ Unset") + """ |
    | **GCP** | `GOOGLE_APPLICATION_CREDENTIALS` or `GCP_API_KEY` | """ + ("✅ Set" if os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("GCP_API_KEY") else "❌ Unset") + """ |
    """)
    st.caption("⚠️ Security Note: Secrets are never logged or stored in plain-text database tables.")
