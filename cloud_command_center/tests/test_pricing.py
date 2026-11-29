"""
Unit and Integration Tests for Real Cloud Pricing Connectors (Phase 2)
======================================================================
Verifies:
1. Azure Retail Prices response parsing, currency, and on-demand pricing extraction.
2. AWS Price List response parsing and auth-required status handling.
3. GCP Cloud Billing Catalog SKU parsing and auth handling.
4. Comparable instance specification mapping across tiers.
5. Caching and SQLite persistence of pricing records.
"""

import pytest
from unittest.mock import patch, MagicMock
import json

from cloud_command_center.database.models import CloudPricingRecord
from cloud_command_center.providers.azure_provider import AzureProvider
from cloud_command_center.providers.aws_provider import AWSProvider
from cloud_command_center.providers.gcp_provider import GCPProvider
from cloud_command_center.pricing.pricing_collector import PricingCollector, COMPARABLE_TIERS
from cloud_command_center.database.db import DatabaseManager

# -----------------------------------------------------------------------------
# 1. Azure Retail Prices Connector Tests
# -----------------------------------------------------------------------------
def test_azure_pricing_response_parsing():
    az = AzureProvider()

    mock_azure_response = {
        "Items": [
            {
                "armSkuName": "Standard_D2s_v5",
                "skuName": "Standard_D2s_v5",
                "serviceName": "Virtual Machines",
                "armRegionName": "eastus",
                "type": "Consumption",
                "unitPrice": 0.096,
                "currencyCode": "USD",
                "reservationTerm": None,
                "meterName": "D2s v5",
                "productName": "Virtual Machines Dsv5 Series"
            }
        ]
    }

    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(mock_azure_response).encode("utf-8")
    mock_resp.status = 200
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = None

    with patch("urllib.request.urlopen", return_value=mock_resp):
        record = az.fetch_pricing(region="eastus", instance_type="Standard_D2s_v5", operating_system="Linux")
        assert record.provider == "azure"
        assert record.instance_type == "Standard_D2s_v5"
        assert record.hourly_price == 0.096
        assert record.currency == "USD"
        assert record.data_status == "valid"
        assert record.v_cpu == 2
        assert record.memory_gb == 8.0

def test_azure_pricing_missing_sku():
    az = AzureProvider()
    mock_empty_resp = {"Items": []}
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(mock_empty_resp).encode("utf-8")
    mock_resp.status = 200
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = None

    with patch("urllib.request.urlopen", return_value=mock_resp):
        record = az.fetch_pricing(region="eastus", instance_type="NonExistent_SKU")
        assert record.hourly_price == 0.0
        assert record.data_status == "unavailable"

# -----------------------------------------------------------------------------
# 2. AWS Price List Connector Tests
# -----------------------------------------------------------------------------
def test_aws_pricing_without_credentials_reports_auth_required():
    aws = AWSProvider()
    aws.api_key = None
    aws.api_secret = None

    record = aws.fetch_pricing(region="us-east-1", instance_type="t3.large")
    assert record.provider == "aws"
    assert record.hourly_price == 0.0
    assert record.data_status == "auth_required"
    assert "Requires AWS_ACCESS_KEY_ID" in record.error_message

def test_aws_pricing_parsing_with_mocked_boto3():
    aws = AWSProvider()
    aws.api_key = "mock_key"
    aws.api_secret = "mock_secret"

    mock_price_item = {
        "terms": {
            "OnDemand": {
                "term_1": {
                    "priceDimensions": {
                        "dim_1": {
                            "pricePerUnit": {"USD": "0.0832"}
                        }
                    }
                }
            }
        }
    }

    mock_client = MagicMock()
    mock_client.get_products.return_value = {
        "PriceList": [json.dumps(mock_price_item)]
    }

    with patch("boto3.client", return_value=mock_client):
        record = aws.fetch_pricing(region="us-east-1", instance_type="t3.large")
        assert record.provider == "aws"
        assert record.hourly_price == 0.0832
        assert record.data_status == "valid"

# -----------------------------------------------------------------------------
# 3. GCP Billing Catalog Connector Tests
# -----------------------------------------------------------------------------
def test_gcp_pricing_without_credentials_reports_auth_required():
    gcp = GCPProvider()
    gcp.api_key = None
    gcp.credentials_path = None

    record = gcp.fetch_pricing(region="us-central1", instance_type="e2-standard-2")
    assert record.provider == "gcp"
    assert record.hourly_price == 0.0
    assert record.data_status == "auth_required"

def test_gcp_pricing_parsing_with_mocked_skus():
    gcp = GCPProvider()
    gcp.api_key = "mock_gcp_key"

    mock_gcp_resp = {
        "skus": [
            {
                "description": "Compute Engine E2-standard-2 in us-central1",
                "serviceRegions": ["us-central1"],
                "pricingInfo": [
                    {
                        "pricingExpression": {
                            "tieredRates": [
                                {
                                    "unitPrice": {
                                        "currencyCode": "USD",
                                        "units": "0",
                                        "nanos": 67000000  # 0.067 USD
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps(mock_gcp_resp).encode("utf-8")
    mock_resp.status = 200
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.__exit__.return_value = None

    with patch("urllib.request.urlopen", return_value=mock_resp):
        record = gcp.fetch_pricing(region="us-central1", instance_type="e2-standard-2")
        assert record.provider == "gcp"
        assert record.hourly_price == 0.067
        assert record.data_status == "valid"

# -----------------------------------------------------------------------------
# 4. Pricing Collector & Database Caching Tests
# -----------------------------------------------------------------------------
def test_comparable_tiers_definition():
    assert "tier_2vcpu_8gb" in COMPARABLE_TIERS
    tier = COMPARABLE_TIERS["tier_2vcpu_8gb"]
    assert tier["v_cpu"] == 2
    assert tier["memory_gb"] == 8.0
    assert "aws" in tier["instances"]
    assert "azure" in tier["instances"]
    assert "gcp" in tier["instances"]

def test_pricing_collector_caching_and_db(tmp_path):
    test_db = str(tmp_path / "test_pricing.db")
    db = DatabaseManager(test_db)
    collector = PricingCollector(db=db)

    # Mock Azure provider response
    mock_rec = CloudPricingRecord(
        provider="azure",
        service_name="Virtual Machines",
        instance_type="Standard_D2s_v5",
        region="eastus",
        v_cpu=2,
        memory_gb=8.0,
        hourly_price=0.096,
        currency="USD",
        source="mock",
        data_status="valid"
    )

    with patch.object(collector.providers["azure"], "fetch_pricing", return_value=mock_rec):
        res1 = collector.get_price("azure", "eastus", "Standard_D2s_v5")
        assert res1.hourly_price == 0.096
        db.save_pricing_record(res1)

        # Second call should read from memory cache
        with patch.object(collector.providers["azure"], "fetch_pricing", side_effect=Exception("Should not be called")):
            res2 = collector.get_price("azure", "eastus", "Standard_D2s_v5")
            assert res2.hourly_price == 0.096

    # Verify SQLite DB has saved records
    db_records = db.get_pricing_records(provider="azure")
    assert len(db_records) >= 1
    assert db_records[0]["hourly_price"] == 0.096
