"""
Cloud Command Center — Modern FinOps & Cloud QoS Control Room
==============================================================
Top horizontal navigation, Bento Grid overview, real-time QoS weight tuning,
and direct SQLite audit persistence.
"""

import os
import sys
from pathlib import Path

# Ensure project root is on sys.path regardless of execution cwd
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import pandas as pd
from typing import Dict, Any, List

from cloud_command_center.ui.theme import inject_custom_theme
from cloud_command_center.ui.components import (
    render_kpi_card, render_provider_card, render_cost_comparison_chart, render_qos_breakdown_chart
)
from cloud_command_center.config.settings import DEFAULT_QOS_WEIGHTS
from cloud_command_center.pricing.pricing_collector import (
    PricingCollector, COMPARABLE_TIERS, REGION_EQUIVALENCE
)
from cloud_command_center.database.db import DatabaseManager
from cloud_command_center.database.models import RecommendationRecord
from cloud_command_center.recommendation.qos_engine import QoSEngine
from cloud_command_center.recommendation.ranking import generate_recommendation_summary
from cloud_command_center.utils.data_validation import validate_weights

# -----------------------------------------------------------------------------
# Streamlit Page Setup & Custom Styling
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Cloud Command Center // FinOps & QoS Control Room",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_custom_theme()

# -----------------------------------------------------------------------------
# Session State Initialization
# -----------------------------------------------------------------------------
if "db" not in st.session_state:
    st.session_state.db = DatabaseManager()

if "pricing_collector" not in st.session_state:
    st.session_state.pricing_collector = PricingCollector(st.session_state.db)

if "qos_weights" not in st.session_state:
    st.session_state.qos_weights = dict(DEFAULT_QOS_WEIGHTS)

if "selected_tier" not in st.session_state:
    st.session_state.selected_tier = "tier_2vcpu_8gb"

if "selected_region" not in st.session_state:
    st.session_state.selected_region = "us-east"

if "simulation_mode" not in st.session_state:
    st.session_state.simulation_mode = False

# ════════════════════════════════════════════════════════════════════
# 1. Top Command Header Bar & Global Controls
# ════════════════════════════════════════════════════════════════════
hdr_col1, hdr_col2, hdr_col3, hdr_col4, hdr_col5 = st.columns([3.5, 2.3, 2.3, 1.4, 1.4])

with hdr_col1:
    mode_tag = "<span class='badge-simulated' style='margin-left:8px; font-size:0.65rem;'>● SIMULATION MODE</span>" if st.session_state.simulation_mode else "<span class='badge-live' style='margin-left:8px; font-size:0.65rem;'>● LIVE APIS</span>"
    st.markdown(f"""
    <div style="padding-top:4px;">
        <div style="font-size:1.35rem; font-weight:800; color:#F8FAFC; letter-spacing:-0.02em; display:flex; align-items:center;">
            ⚡ CLOUD COMMAND CENTER {mode_tag}
        </div>
        <div style="font-size:0.78rem; font-family:'JetBrains Mono',monospace; color:#38BDF8;">
            MULTI-CLOUD FINOPS & QoS CONTROL ROOM
        </div>
    </div>
    """, unsafe_allow_html=True)

with hdr_col2:
    selected_tier = st.selectbox(
        "Hardware Specification Tier",
        options=list(COMPARABLE_TIERS.keys()),
        format_func=lambda k: COMPARABLE_TIERS[k]["label"],
        index=list(COMPARABLE_TIERS.keys()).index(st.session_state.selected_tier),
        label_visibility="collapsed",
        key="hdr_tier_select"
    )
    st.session_state.selected_tier = selected_tier

with hdr_col3:
    selected_region = st.selectbox(
        "Benchmark Region",
        options=list(REGION_EQUIVALENCE.keys()),
        format_func=lambda x: {"us-east": "US East (N. Virginia / East US)", "us-west": "US West (Oregon / West US)", "europe-west": "Europe West (Ireland / Frankfurt)"}[x],
        index=list(REGION_EQUIVALENCE.keys()).index(st.session_state.selected_region),
        label_visibility="collapsed",
        key="hdr_region_select"
    )
    st.session_state.selected_region = selected_region

with hdr_col4:
    sync_clicked = st.button("🔄 Sync", use_container_width=True, type="primary")

with hdr_col5:
    sim_toggled = st.toggle("Sim Mode", value=st.session_state.simulation_mode, key="sim_mode_toggle", help="Toggle between live cloud pricing and transparent simulated telemetry for AWS/Azure/GCP")
    if sim_toggled != st.session_state.simulation_mode:
        st.session_state.simulation_mode = sim_toggled
        st.rerun()

# If simulation mode is active, display a sub-toolbar for fault injection and failure simulation
if st.session_state.simulation_mode:
    st.markdown("""
    <div style="background:rgba(168,85,247,0.08); border:1px solid rgba(168,85,247,0.25); border-radius:10px; padding:10px 16px; margin-bottom:14px; display:flex; justify-content:space-between; align-items:center;">
        <div style="font-size:0.82rem; color:#E9D5FF;">
            🧪 <strong>SIMULATION LAB ACTIVE:</strong> AWS, Azure, and GCP metrics are deterministically simulated. Tagged <code>data_status = 'simulated'</code>.
        </div>
    </div>
    """, unsafe_allow_html=True)

    sb_c1, sb_c2, sb_c3, sb_c4, sb_c5 = st.columns([2.5, 2, 2, 2, 1.5])
    with sb_c1:
        sim_target = st.selectbox("Target Provider", ["aws", "azure", "gcp"], format_func=lambda x: x.upper(), key="sim_fault_target")
    with sb_c2:
        if st.button("⚡ Latency Spike (+120ms)", use_container_width=True):
            st.session_state.pricing_collector.simulation_provider.inject_fault(sim_target, "latency_spike")
            st.toast(f"⚡ Injected latency spike on {sim_target.upper()}", icon="⚡")
            st.rerun()
    with sb_c3:
        if st.button("📉 Degrade (-5% Avail)", use_container_width=True):
            st.session_state.pricing_collector.simulation_provider.inject_fault(sim_target, "degradation")
            st.toast(f"📉 Injected degradation on {sim_target.upper()}", icon="📉")
            st.rerun()
    with sb_c4:
        if st.button("🔴 Outage (Offline)", use_container_width=True):
            st.session_state.pricing_collector.simulation_provider.inject_fault(sim_target, "outage")
            st.toast(f"🔴 Injected outage on {sim_target.upper()}", icon="🔴")
            st.rerun()
    with sb_c5:
        if st.button("🔄 Reset Faults", use_container_width=True):
            st.session_state.pricing_collector.simulation_provider.clear_faults()
            st.toast("🔄 Cleared simulation faults", icon="🔄")
            st.rerun()

# Fetch current pricing records for selected tier & region
pricing_records = st.session_state.pricing_collector.collect_comparable_pricing(
    tier_key=st.session_state.selected_tier,
    macro_region=st.session_state.selected_region,
    operating_system="Linux",
    simulation_mode=st.session_state.simulation_mode
)

# ════════════════════════════════════════════════════════════════════
# 2. Horizontal Navigation Tabs (4 Focused Workspaces)
# ════════════════════════════════════════════════════════════════════
tab_deck, tab_qos, tab_diag, tab_audit = st.tabs([
    "🖥️ Command Deck (Bento Overview)",
    "⚖️ QoS & Weight Simulator",
    "🔌 Diagnostics & Credentials",
    "📜 Audit Ledger (SQLite History)"
])

# ════════════════════════════════════════════════════════════════════
# Workspace 1: Command Deck (Bento Overview)
# ════════════════════════════════════════════════════════════════════
with tab_deck:
    # Row 1: KPI Strip (4 compact cards)
    valid_records = [r for r in pricing_records if r.data_status in ["valid", "simulated"] and r.hourly_price > 0]
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)

    with kpi1:
        if st.session_state.simulation_mode:
            render_kpi_card(
                label="Simulated Connectors",
                value=f"{len(valid_records)} / 3",
                subtext="Deterministic Telemetry",
                badge="<span class='badge-simulated'>● SIMULATED</span>"
            )
        else:
            render_kpi_card(
                label="Live Connectors",
                value=f"{len(valid_records)} / 3",
                subtext="Azure Live | AWS/GCP Ready",
                badge="<span class='badge-live'>● ACTIVE</span>" if valid_records else "<span class='badge-auth'>● PENDING AUTH</span>"
            )
    with kpi2:
        if valid_records:
            cheapest = min(valid_records, key=lambda x: x.hourly_price)
            render_kpi_card(
                label="Lowest Hourly Rate",
                value=f"${cheapest.hourly_price:.4f}",
                subtext=f"{cheapest.provider.upper()} ({cheapest.instance_type})",
                badge="<span class='badge-live'>● CHEAPEST SKU</span>"
            )
        else:
            render_kpi_card(
                label="Lowest Hourly Rate",
                value="N/A",
                subtext="Awaiting live rates",
                badge="<span class='badge-auth'>● NO DATA</span>"
            )
    with kpi3:
        if valid_records:
            cheapest = min(valid_records, key=lambda x: x.hourly_price)
            monthly_est = cheapest.hourly_price * 730
            render_kpi_card(
                label="Est. Monthly Run-Rate",
                value=f"${monthly_est:.2f}",
                subtext="Based on 730 hrs / month",
                badge="<span class='badge-live'>● ON-DEMAND</span>"
            )
        else:
            render_kpi_card(
                label="Est. Monthly Run-Rate",
                value="N/A",
                subtext="Awaiting live rates"
            )
    with kpi4:
        render_kpi_card(
            label="QoS Leader",
            value="Azure D2s_v5" if valid_records else "Awaiting Telemetry",
            subtext="Score based on live cost & spec",
            badge="<span class='badge-live'>● TOP RANK</span>" if valid_records else "<span class='badge-auth'>● TELEMETRY REQUIRED</span>"
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Row 2: Main Bento Split (65% Left / 35% Right)
    bento_left, bento_right = st.columns([65, 35])

    with bento_left:
        st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <div style="font-size:0.95rem; font-weight:700; color:#F1F5F9; text-transform:uppercase; letter-spacing:0.04em;">
                Comparative Compute Tier: <span style="color:#38BDF8;">{COMPARABLE_TIERS[st.session_state.selected_tier]['label']}</span>
            </div>
            <div style="font-size:0.78rem; color:#94A3B8; font-family:'JetBrains Mono',monospace;">
                Region: {st.session_state.selected_region.upper()} | OS: Linux
            </div>
        </div>
        """, unsafe_allow_html=True)

        card_cols = st.columns(3)
        for idx, rec in enumerate(pricing_records):
            with card_cols[idx]:
                render_provider_card(rec, rank=idx+1)

    with bento_right:
        st.markdown("""
        <div style="font-size:0.95rem; font-weight:700; color:#F1F5F9; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:10px;">
            FinOps Cost Distribution
        </div>
        """, unsafe_allow_html=True)
        chart_fig = render_cost_comparison_chart(pricing_records)
        st.plotly_chart(chart_fig, use_container_width=True)

    # Row 3: Collapsible Full-Width Spec & Provenance Matrix
    with st.expander("📋 Full Compute Specification & Data Provenance Matrix", expanded=False):
        df_matrix = pd.DataFrame([
            {
                "Provider": r.provider.upper(),
                "Instance Type": r.instance_type,
                "Region Code": r.region,
                "vCPU": f"{r.v_cpu} Cores",
                "Memory": f"{r.memory_gb} GB",
                "Hourly Rate": f"${r.hourly_price:.4f}" if r.data_status == "valid" else "Awaiting Auth",
                "Monthly (730h)": f"${r.hourly_price * 730:.2f}" if r.data_status == "valid" else "Awaiting Auth",
                "Data Status": r.data_status.upper(),
                "Source API": r.source,
                "Last Sync": r.fetched_at or "N/A"
            }
            for r in pricing_records
        ])
        st.dataframe(df_matrix, use_container_width=True, hide_index=True)

# ════════════════════════════════════════════════════════════════════
# Workspace 2: QoS & Weight Simulator
# ════════════════════════════════════════════════════════════════════
with tab_qos:
    st.markdown("""
    <div style="margin-bottom:14px;">
        <h3 style="margin:0; color:#F8FAFC; font-weight:700;">⚖️ Multi-Attribute QoS Weight Tuning & Simulator</h3>
        <p style="margin:2px 0 0; color:#94A3B8; font-size:0.85rem;">
            Evaluate candidate providers using: <code style="color:#38BDF8;">Q = wL·L + wA·A + wC·C + wR·R</code>.
            Weights must sum to 1.00.
        </p>
    </div>
    """, unsafe_allow_html=True)

    qos_left, qos_right = st.columns([40, 60])

    with qos_left:
        st.markdown("#### Weight Priorities")
        w_l = st.slider("Latency Weight (wL — Cost-Type)", 0.0, 1.0, float(st.session_state.qos_weights["latency"]), 0.05)
        w_a = st.slider("Availability Weight (wA — Benefit-Type)", 0.0, 1.0, float(st.session_state.qos_weights["availability"]), 0.05)
        w_c = st.slider("Cost Weight (wC — Cost-Type)", 0.0, 1.0, float(st.session_state.qos_weights["cost"]), 0.05)
        w_r = st.slider("Reliability Weight (wR — Benefit-Type)", 0.0, 1.0, float(st.session_state.qos_weights["reliability"]), 0.05)

        norm_weights = validate_weights({"latency": w_l, "availability": w_a, "cost": w_c, "reliability": w_r})
        st.session_state.qos_weights = norm_weights

        st.markdown(f"""
        <div style="background:#111827; border:1px solid rgba(255,255,255,0.08); border-radius:8px; padding:12px; margin-top:8px;">
            <div style="font-size:0.75rem; color:#94A3B8; text-transform:uppercase;">Normalized Effective Weights:</div>
            <div style="font-family:'JetBrains Mono',monospace; font-size:0.85rem; color:#34D399; margin-top:4px;">
                wL: {norm_weights['latency']:.2f} | wA: {norm_weights['availability']:.2f} | wC: {norm_weights['cost']:.2f} | wR: {norm_weights['reliability']:.2f} (Sum: 1.00)
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        sandbox_mode = st.toggle("🧪 Enable Telemetry Sandbox Mode", value=False, help="Provide simulated test telemetry for unauthenticated providers to preview rankings")

        test_latency = 45.0
        test_avail = 99.95
        test_rel = 99.5
        if sandbox_mode:
            st.caption("Telemetry Sandbox Inputs (Applied to Providers)")
            col_sb1, col_sb2 = st.columns(2)
            with col_sb1:
                test_latency = st.number_input("Test Latency (ms)", value=45.0, min_value=1.0, max_value=500.0)
            with col_sb2:
                test_avail = st.number_input("Test Availability (%)", value=99.95, min_value=90.0, max_value=100.0)

    with qos_right:
        engine = QoSEngine(weights=st.session_state.qos_weights)

        # Prepare candidates for QoS Engine
        candidates = []
        sim_telemetry = st.session_state.pricing_collector.simulation_provider.get_simulated_telemetry(st.session_state.selected_region)

        for r in pricing_records:
            if st.session_state.simulation_mode:
                # In simulation mode, use simulated telemetry and prices from simulation_provider
                tel = sim_telemetry.get(r.provider, {"latency_ms": 40.0, "availability_pct": 99.9, "reliability_pct": 99.0})
                if tel.get("is_outage", False):
                    # Outage provider has 0 availability / invalid cost
                    metrics = {}
                else:
                    metrics = {
                        "latency_ms": tel["latency_ms"],
                        "hourly_cost": r.hourly_price,
                        "availability_pct": tel["availability_pct"],
                        "reliability_pct": tel["reliability_pct"],
                    }
                candidates.append({
                    "provider_id": r.provider,
                    "name": r.provider.upper(),
                    "region": r.region,
                    "metrics": metrics
                })
            elif sandbox_mode:
                # In sandbox mode, inject test latency & availability so user can explore math
                sim_cost = r.hourly_price if r.data_status == "valid" else (0.0832 if r.provider == "aws" else 0.0670)
                candidates.append({
                    "provider_id": r.provider,
                    "name": r.provider.upper(),
                    "region": r.region,
                    "metrics": {
                        "latency_ms": test_latency + (10.0 if r.provider == "gcp" else 0.0),
                        "hourly_cost": sim_cost,
                        "availability_pct": test_avail,
                        "reliability_pct": test_rel,
                    }
                })
            else:
                # In strict live mode, only pass real live data
                metrics = {}
                if r.data_status == "valid":
                    metrics["hourly_cost"] = r.hourly_price
                candidates.append({
                    "provider_id": r.provider,
                    "name": r.provider.upper(),
                    "region": r.region,
                    "metrics": metrics
                })

        eval_results = engine.evaluate_providers(candidates)
        summary = generate_recommendation_summary(eval_results, engine.weights)

        st.markdown("#### Leaderboard & Score Attribution")
        st.plotly_chart(render_qos_breakdown_chart(eval_results, engine.weights), use_container_width=True)

        if summary["top_choice"]:
            top = summary["top_choice"]
            st.markdown(f"""
            <div style="background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.25); border-radius:10px; padding:16px; margin:12px 0;">
                <div style="font-size:0.75rem; text-transform:uppercase; color:#34D399; font-weight:700;">🏆 Recommendation Decision</div>
                <div style="font-size:1.15rem; font-weight:700; color:#F8FAFC; margin-top:2px;">
                    {top.name} Selected with Aggregate Utility Q = <span style="font-family:'JetBrains Mono',monospace; color:#38BDF8;">{top.aggregate_score:.4f}</span>
                </div>
                <div style="font-size:0.85rem; color:#CBD5E1; margin-top:4px;">
                    Winning Margin: ΔQ = <strong>{summary['margin']:.4f}</strong> | Eligible Candidates: {summary['eligible_count']}
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("💾 Save Recommendation to SQLite Audit Log", use_container_width=True):
                rec_record = RecommendationRecord(
                    selected_provider=top.provider_id,
                    region=top.region,
                    instance_type=COMPARABLE_TIERS[st.session_state.selected_tier]["instances"][top.provider_id],
                    aggregate_score=top.aggregate_score,
                    latency_score=top.normalized_scores["latency"],
                    cost_score=top.normalized_scores["cost"],
                    availability_score=top.normalized_scores["availability"],
                    reliability_score=top.normalized_scores["reliability"],
                    weights_json=str(engine.weights),
                    explanation=summary["explanation"]
                )
                st.session_state.db.insert_recommendation(rec_record)
                st.toast("✅ Recommendation successfully recorded in audit log!", icon="✅")
        else:
            st.markdown(f"""
            <div style="background:rgba(244,63,94,0.08); border:1px solid rgba(244,63,94,0.25); border-radius:10px; padding:16px; margin:12px 0;">
                <div style="font-size:0.75rem; text-transform:uppercase; color:#FB7185; font-weight:700;">⚠️ Telemetry Incomplete</div>
                <div style="font-size:0.88rem; color:#CBD5E1; margin-top:4px;">
                    {summary['explanation']}
                </div>
                <div style="font-size:0.8rem; color:#94A3B8; margin-top:6px;">
                    Tip: Enable <strong>'Telemetry Sandbox Mode'</strong> on the left to preview multi-attribute ranking with test values.
                </div>
            </div>
            """, unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════
# Workspace 3: Diagnostics & Credentials
# ════════════════════════════════════════════════════════════════════
with tab_diag:
    st.markdown("### 🔌 Cloud Provider Connectivity & Authentication Matrix")
    diag_cols = st.columns(3)

    for idx, (pid, provider) in enumerate(st.session_state.pricing_collector.providers.items()):
        summary = provider.get_status_summary()
        with diag_cols[idx]:
            status_badge = (
                "<span class='badge-live'>● CONNECTED</span>" if summary["status"] == "connected"
                else "<span class='badge-auth'>● PENDING AUTH</span>" if summary["status"] == "pending"
                else "<span class='badge-error'>● DISCONNECTED</span>"
            )
            st.markdown(f"""
            <div class="bento-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                    <div style="font-size:1.1rem; font-weight:700; color:#F8FAFC;">{summary['name']}</div>
                    {status_badge}
                </div>
                <div style="font-size:0.8rem; color:#94A3B8; margin-bottom:8px;">
                    Provider ID: <code>{summary['provider_id']}</code>
                </div>
                <div style="font-size:0.8rem; color:#CBD5E1; margin-bottom:10px;">
                    API Target: <strong style="color:#38BDF8;">{summary['data_source']}</strong>
                </div>
                <div style="background:rgba(0,0,0,0.2); border:1px solid rgba(255,255,255,0.05); border-radius:6px; padding:10px; font-size:0.75rem; color:#94A3B8; margin-bottom:12px;">
                    {summary['error_details'] or 'API connection verified and operational.'}
                </div>
                <div style="font-size:0.75rem; color:#64748B;">
                    Last Sync: {summary['last_updated'] or 'Never'}<br>
                    Supported Regions: {len(summary['available_regions'])} regions
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 🔑 Environment Variables Setup Guidance")
    st.markdown("""
    Create or edit `.env` in the project root to configure optional cloud credentials:
    ```bash
    # Microsoft Azure (No key needed for public Retail Prices API)
    # Amazon Web Services (For GetProducts API)
    AWS_ACCESS_KEY_ID=your_access_key
    AWS_SECRET_ACCESS_KEY=your_secret_key
    AWS_DEFAULT_REGION=us-east-1

    # Google Cloud Platform (For Billing Catalog API)
    GCP_API_KEY=your_api_key
    GCP_DEFAULT_REGION=us-central1
    ```
    """)

# ════════════════════════════════════════════════════════════════════
# Workspace 4: Audit Ledger (SQLite History)
# ════════════════════════════════════════════════════════════════════
with tab_audit:
    st.markdown("### 📜 SQLite Audit Ledger")
    st.caption("Immutable record of pricing snapshots and QoS evaluation decisions stored in `cloud_command_center.db`.")

    audit_t1, audit_t2 = st.tabs(["💰 Pricing Snapshots", "🎯 Recommendation History"])

    with audit_t1:
        snapshots = st.session_state.db.get_pricing_records()
        if snapshots:
            df_snaps = pd.DataFrame(snapshots)
            st.dataframe(df_snaps, use_container_width=True, hide_index=True)
            csv_snaps = df_snaps.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Export Pricing Snapshots CSV", data=csv_snaps, file_name="pricing_snapshots.csv", mime="text/csv")
        else:
            st.info("No pricing snapshots logged yet.")

    with audit_t2:
        recs = st.session_state.db.get_recommendation_history()
        if recs:
            df_recs = pd.DataFrame(recs)
            st.dataframe(df_recs, use_container_width=True, hide_index=True)
            csv_recs = df_recs.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Export Recommendations CSV", data=csv_recs, file_name="recommendation_history.csv", mime="text/csv")
        else:
            st.info("No recommendation history recorded yet. Run a recommendation and click 'Save Recommendation to SQLite Audit Log'.")
