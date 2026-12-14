"""
FraudGuard - Step 5: Interactive Fraud Analytics Dashboard (Streamlit + Plotly)
Jalankan dengan: streamlit run app.py
"""

from pathlib import Path
import duckdb
import plotly.express as px
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "fraudguard.duckdb"

st.set_page_config(
    page_title="FraudGuard Analytics",
    page_icon="🛡️",
    layout="wide",
)


@st.cache_data(ttl=60)
def load_data():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    predictions = con.execute("SELECT * FROM gold.fraud_predictions").df()
    daily = con.execute("SELECT * FROM gold.daily_summary").df()
    users = con.execute("SELECT * FROM gold.user_risk_profile LIMIT 20").df()
    con.close()
    return predictions, daily, users


def main() -> None:
    st.title("🛡️ FraudGuard — Transaction & Fraud Analytics")
    st.caption("End-to-End Data Engineering Pipeline: Python • DuckDB (Medallion) • Scikit-Learn • Streamlit")

    if not DB_PATH.exists():
        st.error("Database `data/fraudguard.duckdb` belum ditemukan. Jalankan `python src/run_pipeline.py` terlebih dahulu.")
        st.stop()

    predictions, daily, users = load_data()

    # Sidebar Filters
    st.sidebar.header("Filter Data")
    risk_options = ["HIGH", "MEDIUM", "LOW"]
    selected_risks = st.sidebar.multiselect("Risk Level", risk_options, default=risk_options)
    categories = sorted(predictions["category"].unique().tolist())
    selected_categories = st.sidebar.multiselect("Category", categories, default=categories)

    filtered = predictions[
        predictions["risk_level"].isin(selected_risks)
        & predictions["category"].isin(selected_categories)
    ]

    # KPI Row
    total_txn = len(filtered)
    total_vol_m = filtered["amount_idr"].sum() / 1_000_000_000
    flagged_fraud = int((filtered["predicted_fraud"] == 1).sum())
    high_risk_cnt = int((filtered["risk_level"] == "HIGH").sum())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Transactions", f"{total_txn:,}")
    c2.metric("Total Volume", f"Rp {total_vol_m:,.2f} M")
    c3.metric("Predicted Fraud", f"{flagged_fraud:,}")
    c4.metric("High Risk Alerts", f"{high_risk_cnt:,}")

    st.divider()

    # Charts Row
    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.subheader("Tren Transaksi & Fraud Harian")
        fig_daily = px.bar(
            daily,
            x="txn_date",
            y="total_transactions",
            color="fraud_rate_pct",
            color_continuous_scale="Reds",
            labels={
                "txn_date": "Tanggal",
                "total_transactions": "Jumlah Transaksi",
                "fraud_rate_pct": "Fraud Rate (%)",
            },
        )
        fig_daily.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_daily, use_container_width=True)

    with col_right:
        st.subheader("Distribusi Risk Level")
        risk_counts = filtered["risk_level"].value_counts().reset_index()
        risk_counts.columns = ["risk_level", "count"]
        fig_pie = px.pie(
            risk_counts,
            names="risk_level",
            values="count",
            color="risk_level",
            color_discrete_map={"HIGH": "#e74c3c", "MEDIUM": "#f39c12", "LOW": "#2ecc71"},
            hole=0.45,
        )
        fig_pie.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_pie, use_container_width=True)

    # Scatter Plot: Amount vs Risk Score
    st.subheader("Sebaran Nominal Transaksi vs Risk Score")
    sample_df = filtered.head(2000)
    fig_scatter = px.scatter(
        sample_df,
        x="amount_idr",
        y="risk_score",
        color="risk_level",
        color_discrete_map={"HIGH": "#e74c3c", "MEDIUM": "#f39c12", "LOW": "#2ecc71"},
        hover_data=["transaction_id", "user_id", "merchant", "city", "txn_hour"],
        labels={"amount_idr": "Nominal (IDR)", "risk_score": "Risk Score (0-100)"},
    )
    fig_scatter.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_scatter, use_container_width=True)

    # Tables
    tab1, tab2 = st.tabs(["🚨 Top Suspicious Transactions", "👤 Top Risky Users"])
    with tab1:
        cols = [
            "transaction_id", "user_id", "txn_timestamp", "amount_idr",
            "merchant", "category", "city", "risk_score", "risk_level", "predicted_fraud"
        ]
        st.dataframe(filtered[cols].head(50), use_container_width=True, hide_index=True)

    with tab2:
        st.dataframe(users, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
