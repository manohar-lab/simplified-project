# Cloud Command Center — Real Cloud Provider Comparison & QoS Recommendation
## Architecture & Phase 1 Implementation Guide

This project transforms the Cloud Command Center from a simulation-based cloud monitoring system into a production-grade multi-cloud provider comparison and QoS-based recommendation platform.

Initial target providers:
1. **Amazon Web Services (AWS)**
2. **Microsoft Azure**
3. **Google Cloud Platform (GCP)**

---

## 1. Directory Structure

```text
cloud_command_center/
├── app.py                     # Streamlit 7-page comparison dashboard
├── requirements.txt           # Python dependencies
├── .env.example               # Template for API keys & credentials
├── README.md                  # System architecture & setup documentation
├── config/
│   └── settings.py            # Global configuration, weights & defaults
├── providers/
│   ├── base_provider.py       # Common abstract provider interface
│   ├── aws_provider.py        # AWS connector skeleton (Price List / CloudWatch)
│   ├── azure_provider.py      # Azure connector skeleton (Retail Prices API)
│   └── gcp_provider.py        # GCP connector skeleton (Billing Catalog API)
├── monitoring/
│   └── latency_monitor.py     # Live latency probe interface
├── pricing/
│   └── pricing_collector.py   # Instance pricing collector & normalizer
├── recommendation/
│   ├── qos_engine.py          # Mathematical QoS evaluation engine (Q = Σ wᵢ qᵢ)
│   └── ranking.py             # Explainability & recommendation summary generator
├── database/
│   ├── models.py              # Dataclass entity schemas
│   └── db.py                  # SQLite database manager
├── utils/
│   ├── data_validation.py     # Metric & weight validation utilities
│   └── timestamps.py          # UTC ISO timestamp handlers
└── tests/
    └── test_phase1.py         # Pytest suite for providers, QoS, and DB
```

---

## 2. Mathematical QoS Evaluation Formula

$$Q = w_L \cdot L + w_A \cdot A + w_C \cdot C + w_R \cdot R$$

Where:
- $L$ = Normalized Latency Score *(Cost-type: lower ms is better)*
- $A$ = Availability Score *(Benefit-type: higher % uptime is better)*
- $C$ = Normalized Cost Score *(Cost-type: lower hourly rate is better)*
- $R$ = Reliability Score *(Benefit-type: higher MTBF / SLA is better)*

**Default Weights (Sum = 1.00):**
- Latency ($w_L$): **0.35**
- Availability ($w_A$): **0.30**
- Cost ($w_C$): **0.20**
- Reliability ($w_R$): **0.15**

---

## 3. SQLite Database Schema

The platform maintains persistent SQLite storage (`cloud_command_center.db`):
- `providers`: Tracks provider IDs, integration status, and data sources.
- `pricing_snapshots`: Logs hourly cost per instance specification and region.
- `performance_metrics`: Stores round-trip latency and uptime measurements.
- `recommendations`: Historical audit trail of all generated QoS rankings with weight snapshots and explanation text.

## 5. Real Cloud Provider Pricing Integration (Phase 2)

### Integrated APIs:
1. **Microsoft Azure:**
   - **API:** Official Azure Retail Prices REST API (`https://prices.azure.com/api/retail/prices`).
   - **Authentication:** None required (Public REST endpoint).
   - **Verification:** Successfully tested against live production Azure API.
   - **Sample Live On-Demand Rates:**
     - `Standard_D2s_v5` (2 vCPU, 8 GB RAM, Linux, East US): **$0.0960 / hour**.
     - `Standard_D4s_v5` (4 vCPU, 16 GB RAM, Linux, East US): **$0.1920 / hour**.

2. **Amazon Web Services (AWS):**
   - **API:** AWS Price List Query API (`pricing` client via Boto3) & AWS Region Index.
   - **Authentication:** Requires `AWS_ACCESS_KEY_ID` & `AWS_SECRET_ACCESS_KEY` in `.env`.
   - **Status:** Integrated. When credentials are not present, connector honestly reports `data_status: auth_required` without fabricating fallback prices.

3. **Google Cloud Platform (GCP):**
   - **API:** Google Cloud Billing Catalog API (`https://cloudbilling.googleapis.com/v1/services/6F81-5844-456A/skus`).
   - **Authentication:** Requires `GCP_API_KEY` (with Cloud Billing API enabled) or `GOOGLE_APPLICATION_CREDENTIALS`.
   - **Status:** Integrated. When credentials are not present, connector reports `data_status: auth_required` without fabricating fallback prices.

### Standardized Comparable Compute Tiers:
- **General Purpose 2 vCPU, 8 GB:** AWS `t3.large` | Azure `Standard_D2s_v5` | GCP `e2-standard-2`
- **General Purpose 4 vCPU, 16 GB:** AWS `m5.xlarge` | Azure `Standard_D4s_v5` | GCP `e2-standard-4`
- **Burstable 2 vCPU, 4 GB:** AWS `t3.medium` | Azure `Standard_B2s` | GCP `e2-medium`

---

## 6. Local Execution & Testing

### Run Tests:
```powershell
python -m pytest cloud_command_center/tests/test_phase1.py -v
```

### Run the Dashboard:
```powershell
streamlit run cloud_command_center/app.py --server.port 8503
```
Open **http://localhost:8503** to access the multi-page comparison console.
  done