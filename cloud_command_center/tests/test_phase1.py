"""
Unit tests for Cloud Command Center Architecture & Phase 1 Modules
===================================================================
Covers:
1. Provider interface contract and default states (AWS, Azure, GCP).
2. QoS Engine normalization and weight validation (sum = 1.0).
3. Handling of incomplete/missing live provider data.
4. Database initialization and CRUD.
"""

import pytest
import os
from cloud_command_center.providers.aws_provider import AWSProvider
from cloud_command_center.providers.azure_provider import AzureProvider
from cloud_command_center.providers.gcp_provider import GCPProvider
from cloud_command_center.recommendation.qos_engine import QoSEngine, safe_normalize
from cloud_command_center.recommendation.ranking import generate_recommendation_summary
from cloud_command_center.database.db import DatabaseManager
from cloud_command_center.database.models import RecommendationRecord
from cloud_command_center.utils.data_validation import validate_weights

# -----------------------------------------------------------------------------
# 1. Provider Interface Tests
# -----------------------------------------------------------------------------
def test_provider_skeletons_interface():
    providers = [AWSProvider(), AzureProvider(), GCPProvider()]
    for p in providers:
        assert p.provider_id in ["aws", "azure", "gcp"]
        assert len(p.get_available_regions()) > 0
        summary = p.get_status_summary()
        assert summary["status"] in ["disconnected", "pending", "connected"]
        assert summary["data_source"] is not None

def test_unconnected_providers_report_no_fake_data():
    aws = AWSProvider()
    pricing = aws.fetch_pricing("us-east-1", "t3.medium")
    # Verify no fake price is returned (hourly_price == 0.0 and data_status indicates auth_required/unavailable)
    assert pricing.hourly_price == 0.0
    assert pricing.data_status in ["auth_required", "unavailable"]
    assert len(aws.get_compute_instances("us-east-1")) > 0

# -----------------------------------------------------------------------------
# 2. QoS Engine & Weight Validation Tests
# -----------------------------------------------------------------------------
def test_qos_weight_validation():
    # Valid default weights
    weights = {"latency": 0.35, "availability": 0.30, "cost": 0.20, "reliability": 0.15}
    validated = validate_weights(weights)
    assert sum(validated.values()) == pytest.approx(1.0, 1e-5)

    # Weights that don't sum to 1.0 get normalized
    unnormalized = {"latency": 0.70, "availability": 0.60, "cost": 0.40, "reliability": 0.30}
    norm = validate_weights(unnormalized)
    assert sum(norm.values()) == pytest.approx(1.0, 1e-5)

    # Negative weights raise ValueError
    with pytest.raises(ValueError):
        validate_weights({"latency": -0.1, "availability": 1.1})

def test_qos_engine_evaluation_with_valid_data():
    engine = QoSEngine()
    candidates = [
        {
            "provider_id": "aws",
            "name": "AWS",
            "region": "us-east-1",
            "metrics": {"latency_ms": 45.0, "hourly_cost": 0.0416, "availability_pct": 99.95, "reliability_pct": 99.9}
        },
        {
            "provider_id": "gcp",
            "name": "GCP",
            "region": "us-central1",
            "metrics": {"latency_ms": 70.0, "hourly_cost": 0.0380, "availability_pct": 99.90, "reliability_pct": 99.5}
        }
    ]
    results = engine.evaluate_providers(candidates)
    assert len(results) == 2
    assert results[0].is_eligible is True
    assert results[0].aggregate_score > 0.0

def test_qos_engine_excludes_missing_data():
    engine = QoSEngine()
    candidates = [
        {
            "provider_id": "azure",
            "name": "Azure",
            "region": "eastus",
            "metrics": {"latency_ms": None, "hourly_cost": 0.040}  # Incomplete data
        }
    ]
    results = engine.evaluate_providers(candidates)
    assert len(results) == 1
    assert results[0].is_eligible is False
    assert "Incomplete live data" in results[0].status_message

    summary = generate_recommendation_summary(results, engine.weights)
    assert summary["top_choice"] is None
    assert summary["eligible_count"] == 0

# -----------------------------------------------------------------------------
# 3. Database Manager Tests
# -----------------------------------------------------------------------------
def test_database_initialization_and_operations(tmp_path):
    test_db = str(tmp_path / "test_ccc.db")
    db = DatabaseManager(test_db)
    providers = db.get_all_providers()
    assert len(providers) == 3
    assert {p["provider_id"] for p in providers} == {"aws", "azure", "gcp"}

    # Insert recommendation
    rec = RecommendationRecord(
        selected_provider="aws",
        region="us-east-1",
        instance_type="t3.medium",
        aggregate_score=0.8542,
        latency_score=0.9100,
        cost_score=0.8200,
        availability_score=0.9900,
        reliability_score=0.9500,
        weights_json='{"latency": 0.35, "availability": 0.30, "cost": 0.20, "reliability": 0.15}',
        explanation="Test explanation"
    )
    db.insert_recommendation(rec)
    history = db.get_recommendation_history()
    assert len(history) == 1
    assert history[0]["selected_provider"] == "aws"
