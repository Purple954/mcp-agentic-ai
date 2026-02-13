"""Dashboard page: KPIs and charts from direct database reads."""

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.components.charts import (
    claims_by_status_pie,
    claims_by_type_bar,
    monthly_claims_line,
    cost_distribution_histogram,
    fraud_risk_histogram,
    claims_by_location_bar,
)

DB_PATH = Path(__file__).parent.parent.parent / "data" / "claims.db"


def get_claims_df() -> pd.DataFrame:
    conn = sqlite3.connect(str(DB_PATH))
    df = pd.read_sql_query("""
        SELECT c.*,
               cl.first_name || ' ' || cl.last_name AS claimant_name,
               v.make || ' ' || v.model AS vehicle,
               p.policy_type, p.annual_premium_gbp
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN claimants cl ON p.claimant_id = cl.claimant_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
    """, conn)
    conn.close()
    return df


def render():
    st.title("Claims Dashboard")
    st.caption("Real-time overview of the insurance claims portfolio")

    df = get_claims_df()

    # KPI row
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("Total Claims", f"{len(df):,}")
    with col2:
        total_payout = df["approved_payout_gbp"].sum()
        st.metric("Total Payouts", f"£{total_payout:,.0f}")
    with col3:
        avg_cost = df["estimated_repair_cost_gbp"].mean()
        st.metric("Avg Repair Cost", f"£{avg_cost:,.0f}")
    with col4:
        high_risk = len(df[df["fraud_risk_score"] > 0.7])
        st.metric("High Risk Claims", high_risk)
    with col5:
        open_claims = len(df[df["claim_status"] == "Open"])
        st.metric("Open Claims", open_claims)

    st.markdown("---")

    # Charts row 1
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(claims_by_status_pie(df), use_container_width=True)
    with col2:
        st.plotly_chart(claims_by_type_bar(df), use_container_width=True)

    # Charts row 2
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(monthly_claims_line(df), use_container_width=True)
    with col2:
        st.plotly_chart(cost_distribution_histogram(df), use_container_width=True)

    # Charts row 3
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(fraud_risk_histogram(df), use_container_width=True)
    with col2:
        st.plotly_chart(claims_by_location_bar(df), use_container_width=True)
