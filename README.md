# 🛡️ FraudGuard — End-to-End Transaction & Fraud Analytics Platform

**FraudGuard** adalah platform analitik data transaksi keuangan *end-to-end* yang dirancang untuk mendeteksi pola anomali dan potensi *fraud* secara otomatis—mulai dari *data ingestion*, transformasi **Medallion Architecture** + *automated data quality checks*, *machine learning scoring*, hingga *interactive dashboard*.

---

## Arsitektur Pipeline

```mermaid
flowchart LR
    A["Data Generator<br/>(Python)"] -->|Parquet| B["Raw Layer<br/>(data/raw)"]
    B -->|Load| C["DuckDB<br/>(Bronze / Silver / Gold)"]
    C -->|DQ Checks & Features| D["ML Anomaly Scoring<br/>(Scikit-Learn Isolation Forest)"]
    D -->|gold.fraud_predictions| E["Streamlit Dashboard<br/>(Interactive Analytics)"]
    F["Pipeline Orchestrator<br/>(run_pipeline.py)"] -.->|Schedules & Logs| A
    F -.-> C
    F -.-> D
```

---

## Tech Stack
* **Language:** Python 3.13, SQL
* **Data Warehouse:** DuckDB (OLAP embedded, Medallion Architecture: `bronze` → `silver` → `gold`)
* **Data Quality:** Automated assertions (null checks, uniqueness, row-count preservation, positive amounts)
* **Machine Learning:** Scikit-Learn (`IsolationForest` unsupervised anomaly detection)
* **Orchestration & Logging:** Modular Python orchestrator (`src/run_pipeline.py`) + file logging (`logs/pipeline.log`)
* **Visualization:** Streamlit + Plotly

---

## Struktur Project

```text
fraudguard/
├── app.py                     # Interactive Streamlit dashboard
├── requirements.txt           # Daftar dependencies Python
├── data/
│   ├── raw/                   # Raw Parquet transactions
│   └── fraudguard.duckdb      # DuckDB Data Warehouse (Bronze, Silver, Gold)
├── logs/
│   └── pipeline.log           # Log eksekusi pipeline
└── src/
    ├── generate_data.py       # Step 1: Generator 10.000 transaksi realistis
    ├── transform_duckdb.py    # Step 2: Medallion Architecture & Data Quality Checks
    ├── score_fraud.py         # Step 3: ML Anomaly Detection & Risk Scoring
    └── run_pipeline.py        # Step 4: End-to-End Pipeline Orchestrator
```

---

## Cara Menjalankan

1. **Aktifkan virtual environment & install dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Jalankan seluruh Data Pipeline (1 command):**
   ```powershell
   python src/run_pipeline.py
   ```

3. **Buka Interactive Dashboard:**
   ```powershell
   streamlit run app.py
   ```

---

## Status Project
- [x] **Step 1:** Setup project & Synthetic Transaction Generator (`src/generate_data.py`)
- [x] **Step 2:** DuckDB Medallion Architecture (Bronze → Silver → Gold) + Automated Data Quality Checks (`src/transform_duckdb.py`)
- [x] **Step 3:** ML Anomaly Detection & Fraud Scoring (`src/score_fraud.py`)
- [x] **Step 4:** End-to-End Pipeline Orchestrator & Logging (`src/run_pipeline.py`)
- [x] **Step 5:** Interactive Dashboard (`app.py`)
