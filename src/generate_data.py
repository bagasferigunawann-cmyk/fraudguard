"""
FraudGuard - Synthetic Financial Transaction Generator
Menghasilkan data transaksi realistis (normal + pola fraud) ke format Parquet.
"""

from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd


def generate_transactions(n_rows: int = 10_000, fraud_ratio: float = 0.03, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    n_fraud = int(n_rows * fraud_ratio)
    n_normal = n_rows - n_fraud

    merchants = [
        "Tokopedia", "Shopee", "GrabFood", "Gojek", "Indomaret",
        "Alfamart", "Traveloka", "PLN", "Telkomsel", "Starbucks",
        "Uniqlo", "Apple Store", "CryptoExchange_X", "LuxuryWatch_Intl"
    ]
    categories = [
        "E-Commerce", "Food & Beverage", "Groceries", "Travel",
        "Utilities", "Electronics", "Crypto", "Luxury"
    ]
    cities_local = ["Jakarta", "Surabaya", "Bandung", "Medan", "Semarang", "Yogyakarta", "Bali"]
    cities_foreign = ["Lagos", "Moscow", "Unknown_VPN", "Cayman Islands"]
    payment_methods = ["Credit Card", "Debit Card", "E-Wallet", "Virtual Account"]

    base_time = datetime(2026, 12, 1, 0, 0, 0)

    # --- Transaksi Normal ---
    normal_timestamps = [
        base_time + timedelta(seconds=int(s))
        for s in rng.integers(0, 14 * 24 * 3600, size=n_normal)
    ]
    normal_df = pd.DataFrame({
        "transaction_id": [f"TXN-{i:07d}" for i in range(1, n_normal + 1)],
        "user_id": [f"USR-{u:04d}" for u in rng.integers(1, 501, size=n_normal)],
        "timestamp": normal_timestamps,
        "amount_idr": np.round(rng.lognormal(mean=11.8, sigma=0.7, size=n_normal), -2),
        "merchant": rng.choice(merchants[:12], size=n_normal),
        "category": rng.choice(categories[:6], size=n_normal),
        "city": rng.choice(cities_local, size=n_normal),
        "payment_method": rng.choice(payment_methods, size=n_normal),
        "is_fraud_label": 0,
    })

    # --- Transaksi Fraud (Nominal tinggi, jam rawan, atau lokasi asing) ---
    fraud_timestamps = [
        base_time + timedelta(days=int(d), hours=int(h), minutes=int(m))
        for d, h, m in zip(
            rng.integers(0, 14, size=n_fraud),
            rng.choice([0, 1, 2, 3, 4, 23], size=n_fraud),
            rng.integers(0, 60, size=n_fraud),
        )
    ]
    fraud_df = pd.DataFrame({
        "transaction_id": [f"TXN-{i:07d}" for i in range(n_normal + 1, n_rows + 1)],
        "user_id": [f"USR-{u:04d}" for u in rng.integers(1, 501, size=n_fraud)],
        "timestamp": fraud_timestamps,
        "amount_idr": np.round(rng.uniform(15_000_000, 95_000_000, size=n_fraud), -3),
        "merchant": rng.choice(merchants[11:], size=n_fraud),
        "category": rng.choice(["Electronics", "Crypto", "Luxury"], size=n_fraud),
        "city": rng.choice(cities_foreign + ["Jakarta"], size=n_fraud),
        "payment_method": rng.choice(["Credit Card", "Virtual Account"], size=n_fraud),
        "is_fraud_label": 1,
    })

    df = pd.concat([normal_df, fraud_df], ignore_index=True)
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df


def main() -> None:
    output_dir = Path(__file__).resolve().parent.parent / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "transactions_raw.parquet"
    df = generate_transactions(n_rows=10_000, fraud_ratio=0.03)
    df.to_parquet(output_path, index=False)

    print(f"Berhasil generate {len(df):,} transaksi -> {output_path}")
    print(f"Distribusi label:\n{df['is_fraud_label'].value_counts().to_string()}")


if __name__ == "__main__":
    main()
