"""
FraudGuard - Step 3: ML Anomaly Detection & Fraud Scoring (Scikit-Learn Isolation Forest)
Membaca fitur dari silver.transactions, menghitung risk_score (0-100) dan risk_level,
lalu menyimpan hasil ke gold.fraud_predictions di DuckDB.
"""

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, precision_score, recall_score, f1_score


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "fraudguard.duckdb"


def run_fraud_scoring() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database tidak ditemukan: {DB_PATH}. Jalankan transform_duckdb.py dulu.")

    con = duckdb.connect(str(DB_PATH))
    df = con.execute("SELECT * FROM silver.transactions").df()

    feature_cols = [
        "amount_idr",
        "txn_hour",
        "is_night_txn",
        "is_foreign_city",
        "amount_to_user_avg_ratio",
    ]
    X = df[feature_cols].fillna(0)

    # Isolation Forest (unsupervised anomaly detection)
    model = IsolationForest(
        n_estimators=200,
        contamination=0.03,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X)

    # decision_function: semakin negatif = semakin anomali
    raw_scores = model.decision_function(X)
    # Normalisasi ke 0-100 (100 = paling berisiko)
    min_s, max_s = raw_scores.min(), raw_scores.max()
    risk_score = np.round(100.0 * (max_s - raw_scores) / (max_s - min_s + 1e-9), 2)

    df["risk_score"] = risk_score
    df["predicted_fraud"] = (model.predict(X) == -1).astype(int)
    df["risk_level"] = pd.cut(
        df["risk_score"],
        bins=[-1, 45, 70, 101],
        labels=["LOW", "MEDIUM", "HIGH"],
    ).astype(str)

    # Simpan ke gold.fraud_predictions
    con.register("scored_df", df)
    con.execute("""
        CREATE OR REPLACE TABLE gold.fraud_predictions AS
        SELECT
            transaction_id,
            user_id,
            txn_timestamp,
            txn_date,
            txn_hour,
            amount_idr,
            merchant,
            category,
            city,
            payment_method,
            is_night_txn,
            is_foreign_city,
            amount_to_user_avg_ratio,
            risk_score,
            risk_level,
            predicted_fraud,
            is_fraud_label
        FROM scored_df
        ORDER BY risk_score DESC;
    """)

    # Evaluasi model terhadap ground-truth label
    y_true = df["is_fraud_label"]
    y_pred = df["predicted_fraud"]
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    print("=== ML FRAUD SCORING (Isolation Forest) ===")
    print(f"  Precision : {precision:.2%}")
    print(f"  Recall    : {recall:.2%}")
    print(f"  F1-Score  : {f1:.2%}")
    print("\nDistribusi Risk Level:")
    print(df["risk_level"].value_counts().to_string())
    print("\nTop 5 Transaksi Paling Berisiko:")
    top5 = (
        df.sort_values("risk_score", ascending=False)[
            ["transaction_id", "user_id", "amount_idr", "city", "risk_score", "risk_level", "is_fraud_label"]
        ]
        .head(5)
    )
    print(top5.to_string(index=False))

    con.close()
    print("\nHasil scoring tersimpan di tabel: gold.fraud_predictions")


if __name__ == "__main__":
    run_fraud_scoring()
