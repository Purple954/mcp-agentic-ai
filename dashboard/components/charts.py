"""Plotly chart helper functions for the dashboard."""

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


def claims_by_status_pie(df: pd.DataFrame) -> go.Figure:
    counts = df["claim_status"].value_counts()
    fig = px.pie(
        values=counts.values,
        names=counts.index,
        title="Claims by Status",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(margin=dict(t=40, b=0, l=0, r=0), height=350)
    return fig


def claims_by_type_bar(df: pd.DataFrame) -> go.Figure:
    counts = df["incident_type"].value_counts().sort_values(ascending=True)
    fig = px.bar(
        x=counts.values,
        y=counts.index,
        orientation="h",
        title="Claims by Incident Type",
        labels={"x": "Count", "y": ""},
        color=counts.values,
        color_continuous_scale="Viridis",
    )
    fig.update_layout(
        margin=dict(t=40, b=0, l=0, r=0),
        height=350,
        showlegend=False,
        coloraxis_showscale=False,
    )
    return fig


def monthly_claims_line(df: pd.DataFrame) -> go.Figure:
    df = df.copy()
    df["month"] = pd.to_datetime(df["date_of_incident"]).dt.to_period("M").astype(str)
    monthly = df.groupby("month").size().reset_index(name="count")
    fig = px.line(
        monthly,
        x="month",
        y="count",
        title="Monthly Claims Volume",
        markers=True,
    )
    fig.update_layout(
        margin=dict(t=40, b=0, l=0, r=0),
        height=350,
        xaxis_title="",
        yaxis_title="Claims",
    )
    return fig


def cost_distribution_histogram(df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        df,
        x="estimated_repair_cost_gbp",
        nbins=30,
        title="Repair Cost Distribution",
        labels={"estimated_repair_cost_gbp": "Estimated Repair Cost (GBP)"},
    )
    fig.update_layout(
        margin=dict(t=40, b=0, l=0, r=0),
        height=350,
        yaxis_title="Count",
    )
    return fig


def fraud_risk_histogram(df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        df,
        x="fraud_risk_score",
        nbins=20,
        title="Fraud Risk Score Distribution",
        labels={"fraud_risk_score": "Fraud Risk Score"},
        color_discrete_sequence=["#e74c3c"],
    )
    fig.update_layout(
        margin=dict(t=40, b=0, l=0, r=0),
        height=350,
        yaxis_title="Count",
    )
    return fig


def claims_by_location_bar(df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    counts = df["location"].value_counts().head(top_n).sort_values(ascending=True)
    fig = px.bar(
        x=counts.values,
        y=counts.index,
        orientation="h",
        title=f"Top {top_n} Claim Locations",
        labels={"x": "Count", "y": ""},
        color=counts.values,
        color_continuous_scale="Blues",
    )
    fig.update_layout(
        margin=dict(t=40, b=0, l=0, r=0),
        height=350,
        showlegend=False,
        coloraxis_showscale=False,
    )
    return fig
