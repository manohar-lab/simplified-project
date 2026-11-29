"""
Database Connection and Initialization
=======================================
SQLite database manager for persisting cloud provider metrics, pricing, and QoS history.
"""

import sqlite3
import os
from typing import Optional, List, Dict, Any
from cloud_command_center.config.settings import DATABASE_PATH
from cloud_command_center.database.models import (
    ProviderInfo, CloudPricingRecord, PerformanceMetric, RecommendationRecord
)
from cloud_command_center.utils.timestamps import get_utc_iso

class DatabaseManager:
    """Manages SQLite storage and query operations."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DATABASE_PATH
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Create necessary tables if they do not exist."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Providers table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS providers (
                provider_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                status TEXT NOT NULL,
                data_source TEXT NOT NULL,
                last_updated TEXT,
                error_details TEXT,
                available_regions TEXT
            )
            """)

            # Standardized real cloud pricing snapshots
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS pricing_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                service_name TEXT NOT NULL,
                instance_type TEXT NOT NULL,
                region TEXT NOT NULL,
                v_cpu INTEGER NOT NULL,
                memory_gb REAL NOT NULL,
                hourly_price REAL NOT NULL,
                currency TEXT DEFAULT 'USD',
                pricing_model TEXT DEFAULT 'OnDemand',
                operating_system TEXT DEFAULT 'Linux',
                source TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                data_status TEXT NOT NULL,
                error_message TEXT,
                UNIQUE(provider, region, instance_type, pricing_model) ON CONFLICT REPLACE
            )
            """)

            # Performance measurements (latency, availability)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider_id TEXT NOT NULL,
                region TEXT NOT NULL,
                metric_type TEXT NOT NULL,
                value REAL NOT NULL,
                status_code INTEGER,
                collected_at TEXT NOT NULL,
                FOREIGN KEY (provider_id) REFERENCES providers (provider_id)
            )
            """)

            # Recommendation history
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                selected_provider TEXT NOT NULL,
                region TEXT NOT NULL,
                instance_type TEXT,
                aggregate_score REAL NOT NULL,
                latency_score REAL NOT NULL,
                cost_score REAL NOT NULL,
                availability_score REAL NOT NULL,
                reliability_score REAL NOT NULL,
                weights_json TEXT NOT NULL,
                explanation TEXT NOT NULL,
                recorded_at TEXT NOT NULL
            )
            """)

            # Seed default provider entries if empty
            cursor.execute("SELECT COUNT(*) FROM providers")
            if cursor.fetchone()[0] == 0:
                initial_providers = [
                    ("aws", "Amazon Web Services", "disconnected", "AWS Price List API", None, "Awaiting query execution.", "us-east-1,us-east-2,us-west-1,us-west-2,eu-west-1"),
                    ("azure", "Microsoft Azure", "disconnected", "Azure Retail Prices REST API", None, "Awaiting query execution.", "eastus,eastus2,westus,westus2,westeurope"),
                    ("gcp", "Google Cloud Platform", "disconnected", "Google Cloud Billing Catalog API", None, "Requires GCP API credentials.", "us-central1,us-east1,europe-west1"),
                ]
                cursor.executemany(
                    "INSERT INTO providers VALUES (?, ?, ?, ?, ?, ?, ?)",
                    initial_providers
                )
            conn.commit()

    def get_all_providers(self) -> List[Dict[str, Any]]:
        """Fetch all registered provider status records."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM providers ORDER BY provider_id")
            return [dict(row) for row in cursor.fetchall()]

    def update_provider_status(self, provider_id: str, status: str, last_updated: Optional[str] = None, error_details: Optional[str] = None):
        """Update integration status of a provider."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            UPDATE providers
            SET status = ?, last_updated = ?, error_details = ?
            WHERE provider_id = ?
            """, (status, last_updated or get_utc_iso(), error_details, provider_id))
            conn.commit()

    def save_pricing_record(self, record: CloudPricingRecord):
        """Insert or replace a pricing record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO pricing_snapshots (
                provider, service_name, instance_type, region,
                v_cpu, memory_gb, hourly_price, currency,
                pricing_model, operating_system, source, fetched_at,
                data_status, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record.provider, record.service_name, record.instance_type, record.region,
                record.v_cpu, record.memory_gb, record.hourly_price, record.currency,
                record.pricing_model, record.operating_system, record.source,
                record.fetched_at or get_utc_iso(), record.data_status, record.error_message
            ))
            conn.commit()

    def save_pricing_records(self, records: List[CloudPricingRecord]):
        """Bulk save pricing records."""
        for r in records:
            self.save_pricing_record(r)

    def get_pricing_records(self, provider: Optional[str] = None, region: Optional[str] = None) -> List[Dict[str, Any]]:
        """Query stored pricing records."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM pricing_snapshots WHERE 1=1"
            params = []
            if provider:
                query += " AND provider = ?"
                params.append(provider)
            if region:
                query += " AND region = ?"
                params.append(region)
            query += " ORDER BY provider, instance_type"
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def insert_recommendation(self, record: RecommendationRecord):
        """Save a recommendation run to history."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO recommendations (
                selected_provider, region, instance_type, aggregate_score,
                latency_score, cost_score, availability_score, reliability_score,
                weights_json, explanation, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record.selected_provider, record.region, record.instance_type,
                record.aggregate_score, record.latency_score, record.cost_score,
                record.availability_score, record.reliability_score,
                record.weights_json, record.explanation, record.recorded_at or get_utc_iso()
            ))
            conn.commit()

    def get_recommendation_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch recent recommendation history."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM recommendations ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]
