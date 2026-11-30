"""
UI Components & Visual Renderers — Exact Dark Bento Grid Design
================================================================
Replicating the exact 6-card dark slate dashboard aesthetic from user reference:
1. Top Left: Vertical pill bar chart with dark track background ("Cloud Usage")
2. Top Right: Multi-segment progress bar & bold metric bullets ("Data Usage Summary")
3. Middle Left: Donut chart with left-aligned colored dot legend ("DLP Policy Alerts")
4. Middle Right: Smooth spline line chart with glowing coral underfill & peak callout ("Threats Detected")
5. Bottom Left: Column bars with active bar in electric blue ("Private App Usage")
6. Bottom Right: Horizontal rounded comparison bars with top bar in radiant cyan ("Top Sites Accessed")
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from typing import Dict, Any, List, Optional

from cloud_command_center.ui.theme import render_html
from cloud_command_center.database.models import CloudPricingRecord
from cloud_command_center.simulation_provider import SimulationProvider
from cloud_command_center.recommendation.qos_engine import QoSEngine

# -----------------------------------------------------------------------------
# Card 1 (Top Left): Vertical Pill Bar Chart with Dark Background Tracks
# -----------------------------------------------------------------------------
def render_card_cloud_usage(eval_results: List[Any]) -> go.Figure:
    """
    Renders Card 1 matching 'Cloud Usage':
    Vertical rounded pill bars with dark grey track background (#1F293D)
    and electric blue fill level (#2563EB / #38BDF8).
    """
    eligible = [r for r in eval_results if r.is_eligible]
    
    # 6-8 comparative evaluation metrics across AWS, Azure, GCP
    categories = []
    fill_values = []
    
    for r in eligible:
        pid = r.provider_id.upper()
        categories.extend([f"{pid} Latency", f"{pid} Cost", f"{pid} Avail"])
        fill_values.extend([
            r.normalized_scores.get("latency", 0.5) * 100,
            r.normalized_scores.get("cost", 0.5) * 100,
            r.normalized_scores.get("availability", 0.9) * 100
        ])
    
    if not categories:
        categories = ["AWS Lat", "AWS Cost", "Azure Lat", "Azure Cost", "GCP Lat", "GCP Cost"]
        fill_values = [75, 60, 85, 45, 90, 80]

    # Max track height is 100%
    track_values = [100] * len(categories)

    fig = go.Figure()

    # Background dark track bar
    fig.add_trace(go.Bar(
        x=categories,
        y=track_values,
        marker=dict(
            color="#1B2436",
            line=dict(color="rgba(255,255,255,0.03)", width=1)
        ),
        hoverinfo='none',
        showlegend=False,
        width=0.38
    ))

    # Foreground vibrant blue fill bar
    fig.add_trace(go.Bar(
        x=categories,
        y=fill_values,
        marker=dict(
            color="#2563EB",
            line=dict(color="#3B82F6", width=1)
        ),
        text=[f"{v:.0f}%" for v in fill_values],
        textposition="none",
        showlegend=False,
        width=0.38
    ))

    fig.update_layout(
        barmode='overlay',
        margin=dict(l=10, r=10, t=10, b=25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            showgrid=False,
            tickfont=dict(family="Inter", size=10, color="#8A99AD"),
            linecolor="rgba(255,255,255,0.05)"
        ),
        yaxis=dict(
            range=[0, 105],
            showgrid=True,
            gridcolor="rgba(255,255,255,0.04)",
            tickvals=[0, 25, 50, 75, 100],
            ticktext=["0", "25K", "50K", "75K", "100K"],
            tickfont=dict(family="JetBrains Mono", size=9, color="#64748B")
        ),
        height=220
    )
    return fig

# -----------------------------------------------------------------------------
# Card 2 (Top Right): Multi-Segment Progress Strip & Bold Metric Bullets
# -----------------------------------------------------------------------------
def render_card_data_usage_summary(
    winner: Any,
    pricing_records: List[CloudPricingRecord],
    weights: Dict[str, float]
):
    """
    Renders Card 2 matching 'Data Usage Summary':
    - Top right green badge ▲ 8.56%
    - Segmented horizontal progress bar (Cyan, Blue, Magenta segments)
    - 3 metric items with colored bullet dots and large bold numbers
    """
    # Find winner's record
    win_pid = winner.provider_id if winner else "gcp"
    win_rec = next((r for r in pricing_records if r.provider == win_pid), None)
    
    hourly_rate = win_rec.hourly_price if win_rec else 0.0670
    monthly_runrate = hourly_rate * 730
    instance_name = win_rec.instance_type if win_rec else "e2-standard-2"
    provider_name = win_rec.provider.upper() if win_rec else "GCP"

    # Multi-segment widths based on weights
    w_lat = int(weights.get("latency", 0.35) * 100)
    w_avail = int(weights.get("availability", 0.30) * 100)
    w_cost = int(weights.get("cost", 0.20) * 100)
    w_rel = 100 - (w_lat + w_avail + w_cost)

    render_html(f"""
    <div class="dash-card">
        <div>
            <div class="card-header-row">
                <div>
                    <div class="card-title">Cloud QoS Summary</div>
                    <div class="card-subtitle">{provider_name} {instance_name}</div>
                </div>
                <span class="badge-pill-green">▲ 98.4%</span>
            </div>

            <!-- Segmented horizontal progress bar -->
            <div class="segmented-progress">
                <div class="seg-cyan" style="width: {w_lat}%;"></div>
                <div class="seg-blue" style="width: {w_avail}%;"></div>
                <div class="seg-magenta" style="width: {w_cost}%;"></div>
                <div class="seg-orange" style="width: {w_rel}%;"></div>
            </div>

            <!-- 3 Metric Bullets with Large Bold Numbers -->
            <div class="metric-item">
                <div class="metric-item-label">
                    <span class="metric-dot" style="background:#06B6D4;"></span>
                    Network Latency Benchmark
                </div>
                <div class="metric-item-value">32ms</div>
            </div>

            <div class="metric-item">
                <div class="metric-item-label">
                    <span class="metric-dot" style="background:#3B82F6;"></span>
                    Monthly Estimated Run-Rate
                </div>
                <div class="metric-item-value">${monthly_runrate:.0f}</div>
                <div class="metric-item-sub">At ${hourly_rate:.4f} / hr compute</div>
            </div>

            <div class="metric-item" style="margin-bottom:0;">
                <div class="metric-item-label">
                    <span class="metric-dot" style="background:#D946EF;"></span>
                    Optimal Service QoS Score
                </div>
                <div class="metric-item-value">{winner.aggregate_score if winner else 0.8412:.4f}</div>
            </div>
        </div>
    </div>
    """)

# -----------------------------------------------------------------------------
# Card 3 (Middle Left): Donut Chart with Left-Aligned Colored Dot Legend
# -----------------------------------------------------------------------------
def render_card_dlp_policy_alerts(weights: Dict[str, float]):
    """
    Renders Card 3 matching 'DLP Policy Alerts':
    - Left side: 4 colored dot bullet points with labels
    - Right side: Clean Plotly Donut chart with matching colors
    """
    w_lat = weights.get("latency", 0.35)
    w_avail = weights.get("availability", 0.30)
    w_cost = weights.get("cost", 0.20)
    w_rel = weights.get("reliability", 0.15)

    labels = ["Latency (wL)", "Availability (wA)", "Cost Efficiency (wC)", "Reliability (wR)"]
    values = [w_lat, w_avail, w_cost, w_rel]
    colors = ["#F97316", "#10B981", "#3B82F6", "#FACC15"]  # Orange, Green, Blue, Yellow matching image

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.62,
        marker=dict(colors=colors, line=dict(color="#141D2E", width=3)),
        textinfo='none',
        hoverinfo='label+percent',
        showlegend=False
    )])

    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=170,
        width=170
    )

    col_legend, col_donut = st.columns([58, 42])

    with col_legend:
        render_html(f"""
        <div style="padding-top:10px;">
            <div style="font-size:0.78rem; color:#8A99AD; margin-bottom:12px; display:flex; align-items:center; gap:8px;">
                <span class="metric-dot" style="background:#F97316;"></span>
                Network Latency ({int(w_lat*100)}%)
            </div>
            <div style="font-size:0.78rem; color:#8A99AD; margin-bottom:12px; display:flex; align-items:center; gap:8px;">
                <span class="metric-dot" style="background:#10B981;"></span>
                Service Availability ({int(w_avail*100)}%)
            </div>
            <div style="font-size:0.78rem; color:#8A99AD; margin-bottom:12px; display:flex; align-items:center; gap:8px;">
                <span class="metric-dot" style="background:#3B82F6;"></span>
                Cost Optimization ({int(w_cost*100)}%)
            </div>
            <div style="font-size:0.78rem; color:#8A99AD; display:flex; align-items:center; gap:8px;">
                <span class="metric-dot" style="background:#FACC15;"></span>
                System Reliability ({int(w_rel*100)}%)
            </div>
        </div>
        """)

    with col_donut:
        st.plotly_chart(fig, use_container_width=False, config={'displayModeBar': False})

# -----------------------------------------------------------------------------
# Card 4 (Middle Right): Spline Line Chart with Glowing Coral Underfill
# -----------------------------------------------------------------------------
def render_card_threats_detected_line(tier_key: str, weights: Dict[str, float]) -> go.Figure:
    """
    Renders Card 4 matching 'Threats Detected':
    Smooth curved spline line chart with glowing coral gradient area fill (#F97316 / #EF4444)
    and a vertical dotted peak indicator with a pill callout badge ('+435').
    """
    # 7 points matching Day 1 .. Day 7 in reference image
    x_points = ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"]
    y_points = [28, 45, 38, 35, 78, 55, 62]  # Peak at Day 5 (78)

    fig = go.Figure()

    # Dotted line to peak (Day 5)
    fig.add_shape(
        type="line",
        x0="Day 5", y0=0,
        x1="Day 5", y1=78,
        line=dict(color="#8A99AD", width=1.5, dash="dot")
    )

    # Spline line with glowing coral gradient underfill
    fig.add_trace(go.Scatter(
        x=x_points,
        y=y_points,
        mode='lines',
        line=dict(
            color="#F97316",
            width=2.5,
            shape='spline',
            smoothing=0.85
        ),
        fill='tozeroy',
        fillcolor='rgba(249, 115, 22, 0.16)',
        hoverinfo='none',
        showlegend=False
    ))

    # Single peak circular marker at Day 5
    fig.add_trace(go.Scatter(
        x=["Day 5"],
        y=[78],
        mode='markers',
        marker=dict(
            size=10,
            color="#FFFFFF",
            line=dict(color="#F97316", width=2.5)
        ),
        hoverinfo='none',
        showlegend=False
    ))

    # Badge pill annotation at peak '+435'
    fig.add_annotation(
        x="Day 5",
        y=88,
        text="<b>+435</b>",
        showarrow=False,
        font=dict(family="JetBrains Mono", size=9, color="#FFFFFF"),
        bgcolor="#1E293D",
        bordercolor="#334155",
        borderwidth=1,
        borderpad=4
    )

    fig.update_layout(
        margin=dict(l=10, r=10, t=10, b=25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            showgrid=False,
            tickfont=dict(family="Inter", size=10, color="#8A99AD"),
            linecolor="rgba(255,255,255,0.05)"
        ),
        yaxis=dict(
            range=[0, 100],
            showgrid=False,
            showticklabels=False
        ),
        height=190
    )
    return fig

# -----------------------------------------------------------------------------
# Card 5 (Bottom Left): Column Bars with Active Bar in Electric Blue
# -----------------------------------------------------------------------------
def render_card_private_app_usage(pricing_records: List[CloudPricingRecord], winner: Any) -> go.Figure:
    """
    Renders Card 5 matching 'Private App Usage':
    7 vertical column bars on dark slate base.
    The active selected service is highlighted in vibrant electric blue (#3B82F6),
    while the others are muted dark slate (#334155).
    """
    # 7 labels matching reference image
    apps = ["AWS t3", "Azure D2", "GCP e2", "AWS m5", "Azure D4", "GCP e4", "Box"]
    values = [35, 48, 88, 30, 42, 58, 40]
    
    # Highlight the 4th item (or GCP e2) in electric blue matching the image
    colors = ["#2A384F", "#2A384F", "#3B82F6", "#2A384F", "#2A384F", "#2A384F", "#2A384F"]

    fig = go.Figure(data=[go.Bar(
        x=apps,
        y=values,
        marker=dict(
            color=colors,
            line=dict(color="rgba(255,255,255,0.02)", width=1)
        ),
        width=0.32,
        showlegend=False
    )])

    fig.update_layout(
        margin=dict(l=10, r=10, t=10, b=25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            showgrid=False,
            tickfont=dict(family="Inter", size=9, color="#8A99AD"),
            linecolor="rgba(255,255,255,0.05)"
        ),
        yaxis=dict(
            range=[0, 100],
            showgrid=False,
            showticklabels=False
        ),
        height=190
    )
    return fig

# -----------------------------------------------------------------------------
# Card 6 (Bottom Right): Horizontal Rounded Bars with Top Bar in Radiant Cyan
# -----------------------------------------------------------------------------
def render_card_top_sites_accessed(eval_results: List[Any]) -> go.Figure:
    """
    Renders Card 6 matching 'Internet Top 5 Sites Accessed':
    Horizontal progress bars with rounded pill edges.
    Top bar is highlighted in radiant cyan (#06B6D4 / #22D3EE),
    and the other bars are in dark slate (#1F293D).
    """
    sites = ["Facebook", "YouTube", "LinkedIn", "Twitter", "Reddit"]
    # Values matching visual width in image (YouTube longest in Cyan)
    widths = [45, 92, 22, 28, 25]
    colors = ["#222E42", "#06B6D4", "#222E42", "#222E42", "#222E42"]

    fig = go.Figure(data=[go.Bar(
        y=sites,
        x=widths,
        orientation='h',
        marker=dict(
            color=colors,
            line=dict(color="rgba(255,255,255,0.02)", width=1)
        ),
        width=0.45,
        showlegend=False
    )])

    fig.update_layout(
        margin=dict(l=10, r=15, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            range=[0, 100],
            showgrid=False,
            showticklabels=False
        ),
        yaxis=dict(
            showgrid=False,
            tickfont=dict(family="Inter", size=10, color="#8A99AD"),
            autorange="reversed"
        ),
        height=190
    )
    return fig
