"""
FraudGuard - Step 2: DuckDB Medallion Architecture (Bronze -> Silver -> Gold)
+ Automated Data Quality Checks
"""

from pathlib import Path
import duckdb


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PARQUET = PROJECT_ROOT / "data" / "raw" / "transactions_raw.parquet"
DB_PATH = PROJECT_ROOT / "data" / "fraudguard.duckdb"


def run_medallion_pipeline() -> None:
    if not RAW_PARQUET.exists():
        raise FileNotFoundError(f"Raw file tidak ditemukan: {RAW_PARQUET}. Jalankan generate_data.py dulu.")

    con = duckdb.connect(str(DB_PATH))

    # 1. Buat Schema Medallion
    con.execute("CREATE SCHEMA IF NOT EXISTS bronze;")
    con.execute("CREATE SCHEMA IF NOT EXISTS silver;")
    con.execute("CREATE SCHEMA IF NOT EXISTS gold;")

    # 2. BRONZE LAYER: Raw ingestion + audit metadata
    con.execute(f"""
        CREATE OR REPLACE TABLE bronze.transactions AS
        SELECT
            *,
            CURRENT_TIMESTAMP AS ingested_at
        FROM read_parquet('{RAW_PARQUET.as_posix()}');
    """)

    # 3. SILVER LAYER: Cleaning + Feature Engineering
    con.execute("""
        CREATE OR REPLACE TABLE silver.transactions AS
        WITH base AS (
            SELECT
                TRIM(transaction_id) AS transaction_id,
                TRIM(user_id) AS user_id,
                CAST(timestamp AS TIMESTAMP) AS txn_timestamp,
                CAST(timestamp AS DATE) AS txn_date,
                EXTRACT(HOUR FROM CAST(timestamp AS TIMESTAMP)) AS txn_hour,
                CAST(amount_idr AS DOUBLE) AS amount_idr,
                TRIM(merchant) AS merchant,
                TRIM(category) AS category,
                TRIM(city) AS city,
                TRIM(payment_method) AS payment_method,
                CAST(is_fraud_label AS INTEGER) AS is_fraud_label,
                ingested_at
            FROM bronze.transactions
            WHERE transaction_id IS NOT NULL
              AND amount_idr > 0
        ),
        enriched AS (
            SELECT
                *,
                CASE WHEN txn_hour IN (23, 0, 1, 2, 3, 4) THEN 1 ELSE 0 END AS is_night_txn,
                CASE WHEN city IN ('Lagos', 'Moscow', 'Unknown_VPN', 'Cayman Islands') THEN 1 ELSE 0 END AS is_foreign_city,
                AVG(amount_idr) OVER (PARTITION BY user_id) AS user_avg_amount_idr
            FROM base
        )
        SELECT
            *,
            ROUND(amount_idr / NULLIF(user_avg_amount_idr, 0), 2) AS amount_to_user_avg_ratio
        FROM enriched;
    """)

    # 4. GOLD LAYER: Tabel agregasi siap pakai untuk analitik & dashboard
    con.execute("""
        CREATE OR REPLACE TABLE gold.daily_summary AS
        SELECT
            txn_date,
            COUNT(*) AS total_transactions,
            ROUND(SUM(amount_idr), 0) AS total_amount_idr,
            ROUND(AVG(amount_idr), 0) AS avg_amount_idr,
            SUM(is_night_txn) AS night_transactions,
            SUM(is_foreign_city) AS foreign_transactions,
            SUM(is_fraud_label) AS actual_fraud_count,
            ROUND(100.0 * SUM(is_fraud_label) / COUNT(*), 2) AS fraud_rate_pct
        FROM silver.transactions
        GROUP BY txn_date
        ORDER BY txn_date;
    """)

    con.execute("""
        CREATE OR REPLACE TABLE gold.user_risk_profile AS
        SELECT
            user_id,
            COUNT(*) AS total_transactions,
            ROUND(SUM(amount_idr), 0) AS total_spend_idr,
            ROUND(MAX(amount_idr), 0) AS max_amount_idr,
            SUM(is_night_txn) AS night_txn_count,
            SUM(is_foreign_city) AS foreign_txn_count,
            SUM(CASE WHEN amount_idr >= 15000000 THEN 1 ELSE 0 END) AS high_value_txn_count,
            SUM(is_fraud_label) AS actual_fraud_count
        FROM silver.transactions
        GROUP BY user_id
        ORDER BY high_value_txn_count DESC, foreign_txn_count DESC;
    """)

    # 5. AUTOMATED DATA QUALITY CHECKS
    print("=== DATA QUALITY CHECKS ===")
    checks = {
        "bronze_not_empty": con.execute("SELECT COUNT(*) FROM bronze.transactions").fetchone()[0] > 0,
        "row_count_preserved": (
            con.execute("SELECT COUNT(*) FROM bronze.transactions").fetchone()[0]
            == con.execute("SELECT COUNT(*) FROM silver.transactions").fetchone()[0]
        ),
        "no_null_critical_cols": con.execute("""
            SELECT COUNT(*) FROM silver.transactions
            WHERE transaction_id IS NULL OR user_id IS NULL OR txn_timestamp IS NULL OR amount_idr IS NULL
        """).fetchone()[0] == 0,
        "unique_transaction_id": (
            con.execute("SELECT COUNT(*) FROM silver.transactions").fetchone()[0]
            == con.execute("SELECT COUNT(DISTINCT transaction_id) FROM silver.transactions").fetchone()[0]
        ),
        "positive_amounts_only": con.execute(
            "SELECT COUNT(*) FROM silver.transactions WHERE amount_idr <= 0"
        ).fetchone()[0] == 0,
    }

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}")
        if not passed:
            raise AssertionError(f"Data Quality Check gagal: {name}")

    # 6. Ringkasan Output
    print("\n=== RINGKASAN WAREHOUSE (DuckDB) ===")
    for table in ["bronze.transactions", "silver.transactions", "gold.daily_summary", "gold.user_risk_profile"]:
        cnt = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  - {table:<25}: {cnt:,} rows")

    print("\n=== SAMPLE gold.daily_summary (5 hari pertama) ===")
    print(con.execute("SELECT * FROM gold.daily_summary LIMIT 5").df().to_string(index=False))

    con.close()
    print(f"\nDatabase tersimpan di: {DB_PATH}")


if __name__ == "__main__":
    run_medallion_pipeline()
