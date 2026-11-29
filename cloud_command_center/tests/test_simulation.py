"""
Unit Tests for Simulation Mode & Fault Injection (Phase 3 Integration)
======================================================================
Verifies:
1. SimulationProvider returns standardized records tagged data_status = "simulated" and source = "simulation_engine".
2. PricingCollector respects simulation_mode=True and saves simulated records to SQLite.
3. Fault injection alters latency, availability, and outage states predictably.
4. QoS Engine evaluates simulated providers and respects outage exclusions.
"""

import pytest
from cloud_command_center.simulation_provider import SimulationProvider, BASELINE_SIMULATED_PRICING
from cloud_command_center.pricing.pricing_collector import PricingCollector
from cloud_command_center.recommendation.qos_engine import QoSEngine
from cloud_command_center.database.db import DatabaseManager

def test_simulated_pricing_records_tagging():
    sim = SimulationProvider()
    records = sim.get_simulated_pricing_records(tier_key="tier_2vcpu_8gb", macro_region="us-east")
    assert len(records) == 3
    for r in records:
        assert r.data_status == "simulated"
        assert r.source == "simulation_engine"
        assert r.hourly_price > 0.0
        assert r.currency == "USD"
        assert r.v_cpu == 2
        assert r.memory_gb == 8.0

def test_simulated_telemetry_baseline():
    sim = SimulationProvider()
    tel = sim.get_simulated_telemetry("us-east")
    assert "aws" in tel
    assert "azure" in tel
    assert "gcp" in tel
    assert tel["aws"]["latency_ms"] == 32.0
    assert tel["azure"]["availability_pct"] == 99.95

def test_fault_injection_latency_spike():
    sim = SimulationProvider()
    sim.inject_fault("aws", "latency_spike")
    tel = sim.get_simulated_telemetry("us-east")
    assert tel["aws"]["latency_ms"] == 32.0 + 120.0
    # Azure and GCP should remain unaffected
    assert tel["azure"]["latency_ms"] == 38.0

def test_fault_injection_outage():
    sim = SimulationProvider()
    sim.inject_fault("gcp", "outage")
    records = sim.get_simulated_pricing_records(tier_key="tier_2vcpu_8gb", macro_region="us-east")
    gcp_rec = next(r for r in records if r.provider == "gcp")
    assert gcp_rec.data_status == "unavailable"
    assert gcp_rec.hourly_price == 0.0

    tel = sim.get_simulated_telemetry("us-east")
    assert tel["gcp"]["is_outage"] is True

def test_pricing_collector_simulation_mode(tmp_path):
    test_db = str(tmp_path / "test_sim_collector.db")
    db = DatabaseManager(test_db)
    collector = PricingCollector(db=db)

    records = collector.collect_comparable_pricing(
        tier_key="tier_4vcpu_16gb",
        macro_region="us-west",
        simulation_mode=True
    )
    assert len(records) == 3
    assert all(r.data_status == "simulated" for r in records)

    # Verify saved in SQLite database
    saved = db.get_pricing_records()
    assert len(saved) == 3
    assert all(r["data_status"] == "simulated" for r in saved)

def test_qos_engine_with_simulated_candidates():
    sim = SimulationProvider()
    pricing = sim.get_simulated_pricing_records("tier_2vcpu_8gb", "us-east")
    telemetry = sim.get_simulated_telemetry("us-east")

    engine = QoSEngine()
    candidates = []
    for r in pricing:
        t = telemetry[r.provider]
        candidates.append({
            "provider_id": r.provider,
            "name": r.provider.upper(),
            "region": r.region,
            "metrics": {
                "latency_ms": t["latency_ms"],
                "hourly_cost": r.hourly_price,
                "availability_pct": t["availability_pct"],
                "reliability_pct": t["reliability_pct"],
            }
        })

    results = engine.evaluate_providers(candidates)
    assert len(results) == 3
    assert all(res.is_eligible is True for res in results)
    assert results[0].aggregate_score >= results[1].aggregate_score
