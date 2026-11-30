"""
UI Components & Visual Renderers
================================
Modular components for Bento Grid control room:
- KPI metric strip cards
- Side-by-side cloud provider comparison cards
- Transparent dark-grid Plotly cost visualization
- Leaderboard and attribute contribution charts
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, List, Optional

from cloud_command_center.ui.theme import render_html
from cloud_command_center.database.models import CloudPricingRecord

def render_kpi_card(label: str, value: str, subtext: str, badge: Optional[str] = None):
    """Render a single compact metric card for the top Bento row."""
    badge_html = f"<div style='margin-top:6px;'>{badge}</div>" if badge else ""
    render_html(f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-sub">{subtext}</div>
        {badge_html}
    </div>
    """)

def render_provider_card(record: CloudPricingRecord, rank: Optional[int] = None):
    """Render a single cloud provider Bento card."""
    rank_html = f"<span style='color:#38BDF8; font-weight:700; font-size:0.85rem;'>#{rank}</span> " if rank else ""
    
    if record.data_status == "valid":
        badge = '<span class="badge-live">● LIVE API</span>'
        price_display = f"""
        <div class="price-mono">
            ${record.hourly_price:.4f} <span class="price-unit">/ hr</span>
        </div>
        <div style="font-size:0.88rem; color:#CBD5E1; margin:6px 0 12px;">
            Est. Monthly Run-Rate: <strong style="color:#10B981; font-family:'JetBrains Mono',monospace;">${record.hourly_price * 730:.2f}</strong>
        </div>
        """
    elif record.data_status == "simulated":
        badge = '<span class="badge-simulated">● SIMULATED</span>'
        price_display = f"""
        <div class="price-mono" style="color:#C084FC;">
            ${record.hourly_price:.4f} <span class="price-unit">/ hr</span>
        </div>
        <div style="font-size:0.88rem; color:#CBD5E1; margin:6px 0 12px;">
            Est. Monthly Run-Rate: <strong style="color:#C084FC; font-family:'JetBrains Mono',monospace;">${record.hourly_price * 730:.2f}</strong>
        </div>
        """
    elif record.data_status == "auth_required":
        badge = '<span class="badge-auth">● AUTH REQUIRED</span>'
        price_display = f"""
        <div style="font-family:'JetBrains Mono',monospace; font-size:1.4rem; font-weight:700; color:#F59E0B; margin:8px 0;">
            API Key Pending
        </div>
        <div style="font-size:0.8rem; color:#94A3B8; margin-bottom:12px;">
            {record.error_message or 'Configure API credentials in .env to query live rates'}
        </div>
        """
    else:
        badge = '<span class="badge-error">● UNAVAILABLE</span>'
        price_display = f"""
        <div style="font-family:'JetBrains Mono',monospace; font-size:1.4rem; font-weight:700; color:#F43F5E; margin:8px 0;">
            No SKU Match
        </div>
        <div style="font-size:0.8rem; color:#94A3B8; margin-bottom:12px;">
            {record.error_message or 'No active compute rates found'}
        </div>
        """

    render_html(f"""
    <div class="bento-card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <div style="font-size:1.1rem; font-weight:700; color:#F8FAFC;">
                {rank_html}{record.provider.upper()}
            </div>
            {badge}
        </div>
        <div style="margin-bottom:12px;">
            <span class="sku-tag">{record.instance_type}</span>
            <span style="font-size:0.8rem; color:#94A3B8; margin-left:8px;">Region: <code>{record.region}</code></span>
        </div>
        {price_display}
        <hr style="border-color:rgba(255,255,255,0.06); margin:12px 0;">
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; font-size:0.75rem; color:#94A3B8;">
            <div>vCPU: <strong style="color:#F1F5F9;">{record.v_cpu} Core</strong></div>
            <div>RAM: <strong style="color:#F1F5F9;">{record.memory_gb} GB</strong></div>
            <div>OS: <strong style="color:#F1F5F9;">{record.operating_system}</strong></div>
            <div>Model: <strong style="color:#F1F5F9;">{record.pricing_model}</strong></div>
        </div>
        <div style="font-size:0.7rem; color:#64748B; margin-top:10px; word-break:break-all;">
            Source: {record.source}
        </div>
    </div>
    """)

def render_cost_comparison_chart(pricing_records: List[CloudPricingRecord]) -> go.Figure:
    """Create a high-density Plotly horizontal bar chart with dark transparent background."""
    data = []
    for r in pricing_records:
        if r.data_status in ["valid", "simulated"] and r.hourly_price > 0:
            status_tag = "Live" if r.data_status == "valid" else "Simulated"
            data.append({
                "Provider": r.provider.upper(),
                "Instance": r.instance_type,
                "Hourly ($)": r.hourly_price,
                "Monthly ($)": round(r.hourly_price * 730, 2),
                "Label": f"{r.provider.upper()} ({r.instance_type}) [{'SIM' if r.data_status == 'simulated' else 'LIVE'}]"
            })

    fig = go.Figure()

    if data:
        df = pd.DataFrame(data).sort_values(by="Hourly ($)", ascending=True)
        colors = {"AWS": "#F59E0B", "AZURE": "#38BDF8", "GCP": "#34D399"}

        fig.add_trace(go.Bar(
            y=df["Label"],
            x=df["Hourly ($)"],
            orientation="h",
            marker=dict(
                color=[colors.get(p, "#94A3B8") for p in df["Provider"]],
                line=dict(color="rgba(255,255,255,0.15)", width=1)
            ),
            text=[f"${x:.4f} / hr (${m:.1f}/mo)" for x, m in zip(df["Hourly ($)"], df["Monthly ($)"])],
            textposition="auto",
            textfont=dict(family="JetBrains Mono", size=12, color="#FFFFFF")
        ))

        fig.update_layout(
            title=dict(text="Hourly Compute Cost Comparison (USD)", font=dict(family="Inter", size=14, color="#F8FAFC")),
            margin=dict(l=10, r=20, t=35, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(
                showgrid=True,
                gridcolor="rgba(255,255,255,0.06)",
                zeroline=False,
                tickfont=dict(family="JetBrains Mono", color="#94A3B8", size=10)
            ),
            yaxis=dict(
                showgrid=False,
                tickfont=dict(family="Inter", color="#F1F5F9", size=11),
                autorange="reversed"
            ),
            height=260
        )
    else:
        fig.add_annotation(
            text="Awaiting live authenticated rate data to plot comparison",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(family="Inter", size=12, color="#94A3B8")
        )
        fig.update_layout(
            margin=dict(l=10, r=10, t=20, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=260
        )

    return fig

def render_qos_breakdown_chart(ranked_results: List[Any], weights: Dict[str, float]) -> go.Figure:
    """Stacked horizontal bar chart showing individual attribute utility contribution."""
    eligible = [r for r in ranked_results if r.is_eligible]
    fig = go.Figure()

    if not eligible:
        fig.add_annotation(
            text="No candidate providers currently have full live telemetry for QoS evaluation",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(family="Inter", size=12, color="#94A3B8")
        )
        fig.update_layout(
            margin=dict(l=10, r=10, t=20, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=280
        )
        return fig

    providers = [r.name for r in eligible]
    w_lat = weights.get("latency", 0.35)
    w_avail = weights.get("availability", 0.30)
    w_cost = weights.get("cost", 0.20)
    w_rel = weights.get("reliability", 0.15)

    c_lat = [r.normalized_scores["latency"] * w_lat for r in eligible]
    c_avail = [r.normalized_scores["availability"] * w_avail for r in eligible]
    c_cost = [r.normalized_scores["cost"] * w_cost for r in eligible]
    c_rel = [r.normalized_scores["reliability"] * w_rel for r in eligible]

    fig.add_trace(go.Bar(name="Latency (wL*L)", y=providers, x=c_lat, orientation='h', marker_color="#38BDF8"))
    fig.add_trace(go.Bar(name="Availability (wA*A)", y=providers, x=c_avail, orientation='h', marker_color="#34D399"))
    fig.add_trace(go.Bar(name="Cost (wC*C)", y=providers, x=c_cost, orientation='h', marker_color="#F59E0B"))
    fig.add_trace(go.Bar(name="Reliability (wR*R)", y=providers, x=c_rel, orientation='h', marker_color="#A78BFA"))

    fig.update_layout(
        barmode='stack',
        title=dict(text="Aggregate Utility Score Breakdown by Attribute", font=dict(family="Inter", size=13, color="#F8FAFC")),
        margin=dict(l=10, r=10, t=35, b=25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10, color="#94A3B8")),
        xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.06)", tickfont=dict(family="JetBrains Mono", color="#94A3B8", size=10)),
        yaxis=dict(showgrid=False, tickfont=dict(family="Inter", color="#F1F5F9", size=11), autorange="reversed"),
        height=280
    )
    return fig
