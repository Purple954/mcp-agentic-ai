"""
MCP Server 3: Analytics Engine Server
Exposes tools for fraud risk scoring, portfolio analytics, and cost prediction.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Analytics Engine Server")

DB_PATH = Path(__file__).parent.parent / "data" / "claims.db"


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


@mcp.tool()
def calculate_fraud_risk(claim_id: str) -> str:
    """Calculate a detailed fraud risk assessment for a specific claim.
    Analyses 5 risk factors: claim frequency, reporting delay,
    cost-to-value ratio, policy age at claim, and injury claim pattern.
    Returns a risk score (0-1), risk level, and factor breakdown."""
    conn = get_db()

    claim = conn.execute("""
        SELECT c.*, p.claimant_id, p.start_date AS policy_start,
               v.estimated_value_gbp AS vehicle_value
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        WHERE c.claim_id = ?
    """, (claim_id,)).fetchone()

    if not claim:
        conn.close()
        return json.dumps({"error": f"Claim {claim_id} not found"})

    claim = dict(claim)

    # Count claimant's total claims
    claimant_claims = conn.execute("""
        SELECT COUNT(*) FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        WHERE p.claimant_id = ?
    """, (claim["claimant_id"],)).fetchone()[0]

    conn.close()

    factors = {}

    # Factor 1: Claim frequency
    freq_score = min(claimant_claims / 5.0, 1.0)
    factors["claim_frequency"] = {
        "score": round(freq_score, 3),
        "weight": 0.25,
        "detail": f"Claimant has {claimant_claims} claim(s) on record",
        "flag": "HIGH" if claimant_claims >= 3 else "NORMAL",
    }

    # Factor 2: Reporting delay
    incident_date = datetime.fromisoformat(claim["date_of_incident"])
    reported_date = datetime.fromisoformat(claim["date_reported"])
    delay_days = (reported_date - incident_date).days
    delay_score = min(delay_days / 30.0, 1.0)
    factors["reporting_delay"] = {
        "score": round(delay_score, 3),
        "weight": 0.15,
        "detail": f"Reported {delay_days} day(s) after incident",
        "flag": "HIGH" if delay_days > 7 else "NORMAL",
    }

    # Factor 3: Cost to vehicle value ratio
    vehicle_value = claim["vehicle_value"] or 1
    ratio = claim["estimated_repair_cost_gbp"] / vehicle_value
    cost_score = min(ratio, 1.0)
    factors["cost_value_ratio"] = {
        "score": round(cost_score, 3),
        "weight": 0.25,
        "detail": f"Repair cost is {ratio:.0%} of vehicle value ({claim['estimated_repair_cost_gbp']:,.2f} / {vehicle_value:,.2f} GBP)",
        "flag": "HIGH" if ratio > 0.7 else "NORMAL",
    }

    # Factor 4: Policy age at claim
    policy_start = datetime.fromisoformat(claim["policy_start"])
    policy_age_days = (incident_date - policy_start).days
    age_score = max(1.0 - policy_age_days / 365.0, 0.0)
    factors["policy_age"] = {
        "score": round(age_score, 3),
        "weight": 0.20,
        "detail": f"Policy was {policy_age_days} day(s) old at time of incident",
        "flag": "HIGH" if policy_age_days < 60 else "NORMAL",
    }

    # Factor 5: Injury claimed
    injury = bool(claim["injury_claimed"])
    injury_score = 0.3 if injury else 0.0
    factors["injury_claimed"] = {
        "score": round(injury_score, 3),
        "weight": 0.15,
        "detail": "Personal injury claimed" if injury else "No injury claimed",
        "flag": "ELEVATED" if injury else "NORMAL",
    }

    # Weighted overall score
    overall = sum(factors[k]["score"] * factors[k]["weight"] for k in factors)
    overall = round(overall, 3)
    risk_level = "High" if overall > 0.7 else "Medium" if overall > 0.4 else "Low"

    high_flags = [k for k, v in factors.items() if v["flag"] == "HIGH"]

    return json.dumps({
        "claim_id": claim_id,
        "overall_score": overall,
        "risk_level": risk_level,
        "factors": factors,
        "high_risk_flags": high_flags,
        "recommendation": (
            "ESCALATE: Refer to fraud investigation team"
            if overall > 0.7
            else "MONITOR: Review claim details carefully"
            if overall > 0.4
            else "PROCEED: No significant fraud indicators"
        ),
    }, indent=2)


@mcp.tool()
def get_high_risk_claims(threshold: float = 0.7, limit: int = 20) -> str:
    """Get claims with fraud risk scores above the given threshold.
    Default threshold is 0.7. Returns claims sorted by risk score
    descending for fraud investigation prioritisation."""
    conn = get_db()
    rows = conn.execute("""
        SELECT c.claim_id, c.incident_type, c.claim_status,
               c.estimated_repair_cost_gbp, c.fraud_risk_score,
               c.date_of_incident, c.injury_claimed,
               cl.first_name || ' ' || cl.last_name AS claimant_name,
               cl.claimant_id, cl.previous_claims_count,
               v.make || ' ' || v.model AS vehicle
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN claimants cl ON p.claimant_id = cl.claimant_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        WHERE c.fraud_risk_score >= ?
        ORDER BY c.fraud_risk_score DESC
        LIMIT ?
    """, (threshold, limit)).fetchall()

    conn.close()
    return json.dumps({
        "threshold": threshold,
        "count": len(rows),
        "claims": [dict(r) for r in rows],
    }, default=str)


@mcp.tool()
def get_portfolio_analytics() -> str:
    """Get comprehensive portfolio analytics: loss ratio, average claim
    duration, claims frequency by month, cost distribution by incident
    type, and geographic hotspots."""
    conn = get_db()

    # Total premiums vs payouts (loss ratio)
    total_premium = conn.execute(
        "SELECT SUM(annual_premium_gbp) FROM policies"
    ).fetchone()[0] or 0
    total_payout = conn.execute(
        "SELECT SUM(approved_payout_gbp) FROM claims WHERE approved_payout_gbp IS NOT NULL"
    ).fetchone()[0] or 0
    loss_ratio = round(total_payout / total_premium, 3) if total_premium > 0 else 0

    # Average processing time (report to update)
    avg_processing = conn.execute("""
        SELECT AVG(JULIANDAY(updated_at) - JULIANDAY(date_reported))
        FROM claims
    """).fetchone()[0] or 0

    # Monthly claims volume
    monthly = conn.execute("""
        SELECT strftime('%Y-%m', date_of_incident) AS month, COUNT(*) AS count
        FROM claims
        GROUP BY month ORDER BY month
    """).fetchall()

    # Cost by incident type
    cost_by_type = conn.execute("""
        SELECT incident_type,
               COUNT(*) AS count,
               ROUND(AVG(estimated_repair_cost_gbp), 2) AS avg_cost,
               ROUND(SUM(estimated_repair_cost_gbp), 2) AS total_cost
        FROM claims
        GROUP BY incident_type
        ORDER BY total_cost DESC
    """).fetchall()

    # Geographic distribution
    geo = conn.execute("""
        SELECT location, COUNT(*) AS count,
               ROUND(AVG(estimated_repair_cost_gbp), 2) AS avg_cost,
               ROUND(AVG(fraud_risk_score), 3) AS avg_fraud_risk
        FROM claims
        GROUP BY location
        ORDER BY count DESC
    """).fetchall()

    # Fault distribution
    fault = conn.execute("""
        SELECT fault_status, COUNT(*) AS count
        FROM claims GROUP BY fault_status ORDER BY count DESC
    """).fetchall()

    conn.close()
    return json.dumps({
        "loss_ratio": loss_ratio,
        "total_premiums_gbp": round(total_premium, 2),
        "total_payouts_gbp": round(total_payout, 2),
        "average_processing_days": round(avg_processing, 1),
        "monthly_claims": [{"month": r[0], "count": r[1]} for r in monthly],
        "cost_by_incident_type": [
            {"type": r[0], "count": r[1], "avg_cost": r[2], "total_cost": r[3]}
            for r in cost_by_type
        ],
        "geographic_distribution": [
            {"location": r[0], "count": r[1], "avg_cost": r[2], "avg_fraud_risk": r[3]}
            for r in geo
        ],
        "fault_distribution": {r[0]: r[1] for r in fault},
    }, indent=2)


@mcp.tool()
def compare_claim_to_benchmarks(claim_id: str) -> str:
    """Compare a specific claim's cost and characteristics against portfolio
    benchmarks. Flags if the claim is an outlier in terms of repair cost,
    reporting delay, or other metrics."""
    conn = get_db()

    claim = conn.execute("""
        SELECT c.*, v.estimated_value_gbp AS vehicle_value, v.make, v.model
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        WHERE c.claim_id = ?
    """, (claim_id,)).fetchone()

    if not claim:
        conn.close()
        return json.dumps({"error": f"Claim {claim_id} not found"})

    claim = dict(claim)

    # Get benchmarks for same incident type
    benchmarks = conn.execute("""
        SELECT AVG(estimated_repair_cost_gbp) AS avg_cost,
               MIN(estimated_repair_cost_gbp) AS min_cost,
               MAX(estimated_repair_cost_gbp) AS max_cost,
               COUNT(*) AS total_count
        FROM claims WHERE incident_type = ?
    """, (claim["incident_type"],)).fetchone()

    # Get percentile (how many claims cost less)
    lower_count = conn.execute("""
        SELECT COUNT(*) FROM claims
        WHERE incident_type = ? AND estimated_repair_cost_gbp < ?
    """, (claim["incident_type"], claim["estimated_repair_cost_gbp"])).fetchone()[0]

    percentile = round(lower_count / benchmarks["total_count"] * 100, 1) if benchmarks["total_count"] > 0 else 50

    # Reporting delay benchmark
    incident_date = datetime.fromisoformat(claim["date_of_incident"])
    reported_date = datetime.fromisoformat(claim["date_reported"])
    delay = (reported_date - incident_date).days

    avg_delay = conn.execute("""
        SELECT AVG(JULIANDAY(date_reported) - JULIANDAY(date_of_incident))
        FROM claims
    """).fetchone()[0] or 0

    conn.close()

    outliers = []
    if percentile > 90:
        outliers.append(f"Repair cost is in the top 10% for {claim['incident_type']} claims")
    if delay > avg_delay * 2:
        outliers.append(f"Reporting delay ({delay} days) is more than double the average ({avg_delay:.0f} days)")
    if claim["vehicle_value"] and claim["estimated_repair_cost_gbp"] > claim["vehicle_value"] * 0.8:
        outliers.append("Repair cost exceeds 80% of vehicle value — potential write-off")

    return json.dumps({
        "claim_id": claim_id,
        "claim_cost_gbp": claim["estimated_repair_cost_gbp"],
        "incident_type": claim["incident_type"],
        "benchmarks": {
            "avg_cost_gbp": round(benchmarks["avg_cost"], 2),
            "min_cost_gbp": round(benchmarks["min_cost"], 2),
            "max_cost_gbp": round(benchmarks["max_cost"], 2),
            "total_claims_same_type": benchmarks["total_count"],
        },
        "cost_percentile": percentile,
        "reporting_delay_days": delay,
        "avg_reporting_delay_days": round(avg_delay, 1),
        "outlier_flags": outliers,
        "is_outlier": len(outliers) > 0,
    }, indent=2)


@mcp.tool()
def predict_claim_cost(
    incident_type: str,
    vehicle_make: str,
    vehicle_year: int,
    vehicle_value_gbp: float,
    injury_claimed: bool = False,
) -> str:
    """Predict the expected repair/payout cost for a claim based on
    historical data. Returns predicted cost range (low, expected, high)."""
    conn = get_db()

    # Get historical data for similar claims
    rows = conn.execute("""
        SELECT c.estimated_repair_cost_gbp
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        WHERE c.incident_type = ?
        AND v.make = ?
    """, (incident_type, vehicle_make)).fetchall()

    if not rows:
        # Fallback: just incident type
        rows = conn.execute("""
            SELECT estimated_repair_cost_gbp FROM claims
            WHERE incident_type = ?
        """, (incident_type,)).fetchall()

    conn.close()

    if not rows:
        return json.dumps({"error": "Not enough historical data for prediction"})

    costs = sorted(r[0] for r in rows)
    n = len(costs)

    # Vehicle age adjustment
    age = max(1, 2025 - vehicle_year)
    age_factor = max(0.5, 1.0 - age * 0.03)

    # Injury adjustment
    injury_factor = 1.3 if injury_claimed else 1.0

    avg_cost = sum(costs) / n
    predicted = avg_cost * age_factor * injury_factor

    low = costs[int(n * 0.25)] * age_factor * injury_factor
    high = costs[int(n * 0.75)] * age_factor * injury_factor

    return json.dumps({
        "predicted_cost_gbp": round(predicted, 2),
        "range_low_gbp": round(low, 2),
        "range_high_gbp": round(high, 2),
        "based_on_claims": n,
        "incident_type": incident_type,
        "vehicle_make": vehicle_make,
        "adjustments": {
            "vehicle_age_factor": round(age_factor, 3),
            "injury_factor": injury_factor,
        },
    }, indent=2)


if __name__ == "__main__":
    mcp.run()
