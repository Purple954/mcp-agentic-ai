"""Claims Explorer page: Filterable data table with detail view."""

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).parent.parent.parent / "data" / "claims.db"


def get_claims_df() -> pd.DataFrame:
    conn = sqlite3.connect(str(DB_PATH))
    df = pd.read_sql_query("""
        SELECT c.claim_id, c.incident_type, c.claim_status,
               c.date_of_incident, c.date_reported,
               c.estimated_repair_cost_gbp, c.approved_payout_gbp,
               c.fraud_risk_score, c.fault_status, c.location,
               c.injury_claimed, c.police_report_filed,
               c.incident_description, c.assigned_handler,
               cl.first_name || ' ' || cl.last_name AS claimant_name,
               cl.claimant_id, cl.postcode, cl.previous_claims_count,
               v.make || ' ' || v.model AS vehicle,
               v.registration, v.year AS vehicle_year,
               v.estimated_value_gbp AS vehicle_value,
               p.policy_id, p.policy_type, p.annual_premium_gbp,
               p.excess_gbp, p.ncd_years
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN claimants cl ON p.claimant_id = cl.claimant_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        ORDER BY c.date_of_incident DESC
    """, conn)
    conn.close()
    return df


def render():
    st.title("Claims Explorer")
    st.caption("Browse, filter, and inspect individual claims")

    df = get_claims_df()

    # Sidebar filters
    st.sidebar.markdown("### Filters")

    statuses = ["All"] + sorted(df["claim_status"].unique().tolist())
    selected_status = st.sidebar.selectbox("Status", statuses)

    types = ["All"] + sorted(df["incident_type"].unique().tolist())
    selected_type = st.sidebar.selectbox("Incident Type", types)

    risk_level = st.sidebar.select_slider(
        "Min Fraud Risk Score",
        options=[round(x * 0.1, 1) for x in range(11)],
        value=0.0,
    )

    amount_range = st.sidebar.slider(
        "Repair Cost Range (GBP)",
        min_value=0,
        max_value=int(df["estimated_repair_cost_gbp"].max()) + 1000,
        value=(0, int(df["estimated_repair_cost_gbp"].max()) + 1000),
        step=500,
    )

    locations = ["All"] + sorted(df["location"].unique().tolist())
    selected_location = st.sidebar.selectbox("Location", locations)

    # Apply filters
    filtered = df.copy()
    if selected_status != "All":
        filtered = filtered[filtered["claim_status"] == selected_status]
    if selected_type != "All":
        filtered = filtered[filtered["incident_type"] == selected_type]
    if risk_level > 0:
        filtered = filtered[filtered["fraud_risk_score"] >= risk_level]
    filtered = filtered[
        (filtered["estimated_repair_cost_gbp"] >= amount_range[0])
        & (filtered["estimated_repair_cost_gbp"] <= amount_range[1])
    ]
    if selected_location != "All":
        filtered = filtered[filtered["location"] == selected_location]

    # Summary
    st.markdown(f"**Showing {len(filtered)} of {len(df)} claims**")

    # Display table
    display_cols = [
        "claim_id", "claimant_name", "incident_type", "claim_status",
        "date_of_incident", "estimated_repair_cost_gbp",
        "fraud_risk_score", "location", "vehicle",
    ]
    st.dataframe(
        filtered[display_cols].rename(columns={
            "claim_id": "Claim ID",
            "claimant_name": "Claimant",
            "incident_type": "Type",
            "claim_status": "Status",
            "date_of_incident": "Incident Date",
            "estimated_repair_cost_gbp": "Repair Cost (GBP)",
            "fraud_risk_score": "Fraud Risk",
            "location": "Location",
            "vehicle": "Vehicle",
        }),
        use_container_width=True,
        height=400,
    )

    # Detail view
    st.markdown("---")
    st.subheader("Claim Detail")

    claim_ids = filtered["claim_id"].tolist()
    if claim_ids:
        selected_claim = st.selectbox("Select a claim to inspect", claim_ids)
        claim = filtered[filtered["claim_id"] == selected_claim].iloc[0]

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("**Claim Info**")
            st.write(f"**ID:** {claim['claim_id']}")
            st.write(f"**Status:** {claim['claim_status']}")
            st.write(f"**Type:** {claim['incident_type']}")
            st.write(f"**Fault:** {claim['fault_status']}")
            st.write(f"**Handler:** {claim['assigned_handler']}")
            st.write(f"**Incident Date:** {claim['date_of_incident']}")
            st.write(f"**Reported:** {claim['date_reported']}")

        with col2:
            st.markdown("**Financial**")
            st.write(f"**Repair Cost:** £{claim['estimated_repair_cost_gbp']:,.2f}")
            payout = claim['approved_payout_gbp']
            st.write(f"**Approved Payout:** {'£{:,.2f}'.format(payout) if pd.notna(payout) else 'Pending'}")
            st.write(f"**Vehicle Value:** £{claim['vehicle_value']:,.2f}")
            st.write(f"**Policy Premium:** £{claim['annual_premium_gbp']:,.2f}")
            st.write(f"**Excess:** £{claim['excess_gbp']:,.2f}")
            st.write(f"**NCD Years:** {claim['ncd_years']}")

        with col3:
            st.markdown("**Risk & Claimant**")
            risk = claim['fraud_risk_score']
            risk_color = "red" if risk > 0.7 else "orange" if risk > 0.4 else "green"
            st.markdown(f"**Fraud Risk:** :{risk_color}[{risk:.3f}]")
            st.write(f"**Claimant:** {claim['claimant_name']}")
            st.write(f"**Postcode:** {claim['postcode']}")
            st.write(f"**Previous Claims:** {claim['previous_claims_count']}")
            st.write(f"**Injury Claimed:** {'Yes' if claim['injury_claimed'] else 'No'}")
            st.write(f"**Police Report:** {'Yes' if claim['police_report_filed'] else 'No'}")

        with st.expander("Incident Description"):
            st.write(claim["incident_description"])

        with st.expander("Vehicle Details"):
            st.write(f"**Vehicle:** {claim['vehicle']} ({claim['vehicle_year']})")
            st.write(f"**Registration:** {claim['registration']}")
            st.write(f"**Policy:** {claim['policy_id']} ({claim['policy_type']})")

    # CSV download
    st.markdown("---")
    csv = filtered[display_cols].to_csv(index=False)
    st.download_button(
        "Download filtered claims as CSV",
        csv,
        "filtered_claims.csv",
        "text/csv",
    )
