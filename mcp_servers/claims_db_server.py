"""
MCP Server 1: Claims Database Server
Exposes tools to query the SQLite insurance claims database.
"""

import sqlite3
import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Claims Database Server")

DB_PATH = Path(__file__).parent.parent / "data" / "claims.db"


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


@mcp.tool()
def search_claims(
    status: str | None = None,
    incident_type: str | None = None,
    min_amount: float | None = None,
    max_amount: float | None = None,
    claimant_name: str | None = None,
    location: str | None = None,
    limit: int = 20,
) -> str:
    """Search insurance claims with optional filters. Returns matching claims
    as a JSON array. Supports filtering by status, incident type, amount range,
    claimant name (partial match), and location."""
    conn = get_db()
    conditions = []
    params = []

    if status:
        conditions.append("c.claim_status = ?")
        params.append(status)
    if incident_type:
        conditions.append("c.incident_type = ?")
        params.append(incident_type)
    if min_amount is not None:
        conditions.append("c.estimated_repair_cost_gbp >= ?")
        params.append(min_amount)
    if max_amount is not None:
        conditions.append("c.estimated_repair_cost_gbp <= ?")
        params.append(max_amount)
    if claimant_name:
        conditions.append("(cl.first_name || ' ' || cl.last_name) LIKE ?")
        params.append(f"%{claimant_name}%")
    if location:
        conditions.append("c.location LIKE ?")
        params.append(f"%{location}%")

    where = "WHERE " + " AND ".join(conditions) if conditions else ""

    rows = conn.execute(f"""
        SELECT c.claim_id, c.incident_type, c.claim_status,
               c.estimated_repair_cost_gbp, c.approved_payout_gbp,
               c.fraud_risk_score, c.date_of_incident, c.date_reported,
               c.fault_status, c.location, c.injury_claimed,
               cl.first_name || ' ' || cl.last_name AS claimant_name,
               cl.claimant_id,
               v.make || ' ' || v.model AS vehicle,
               v.registration, v.year AS vehicle_year
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN claimants cl ON p.claimant_id = cl.claimant_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        {where}
        ORDER BY c.date_of_incident DESC
        LIMIT ?
    """, params + [limit]).fetchall()

    conn.close()
    return json.dumps([dict(row) for row in rows], default=str)


@mcp.tool()
def get_claim_details(claim_id: str) -> str:
    """Get full details of a specific claim by ID (e.g. CLM-0001).
    Returns the claim joined with policy, vehicle, and claimant info."""
    conn = get_db()
    row = conn.execute("""
        SELECT c.*,
               cl.claimant_id, cl.first_name, cl.last_name,
               cl.date_of_birth, cl.postcode, cl.email, cl.phone,
               cl.licence_years, cl.previous_claims_count,
               v.vehicle_id, v.registration, v.make, v.model,
               v.year AS vehicle_year, v.vehicle_type, v.engine_size_cc,
               v.estimated_value_gbp AS vehicle_value_gbp, v.colour,
               p.policy_id, p.policy_type, p.start_date AS policy_start,
               p.end_date AS policy_end, p.annual_premium_gbp,
               p.excess_gbp, p.ncd_years
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN claimants cl ON p.claimant_id = cl.claimant_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        WHERE c.claim_id = ?
    """, (claim_id,)).fetchone()

    conn.close()
    if row:
        return json.dumps(dict(row), default=str)
    return json.dumps({"error": f"Claim {claim_id} not found"})


@mcp.tool()
def get_claimant_history(claimant_id: str) -> str:
    """Get the full claims history for a claimant by their ID (e.g. CLT-0001).
    Returns all claims filed by this person, useful for identifying
    repeat claimants and suspicious patterns."""
    conn = get_db()
    claimant = conn.execute(
        "SELECT * FROM claimants WHERE claimant_id = ?", (claimant_id,)
    ).fetchone()

    if not claimant:
        conn.close()
        return json.dumps({"error": f"Claimant {claimant_id} not found"})

    claims = conn.execute("""
        SELECT c.claim_id, c.incident_type, c.claim_status,
               c.date_of_incident, c.estimated_repair_cost_gbp,
               c.approved_payout_gbp, c.fraud_risk_score, c.fault_status,
               c.injury_claimed, c.location,
               v.make || ' ' || v.model AS vehicle
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
        WHERE p.claimant_id = ?
        ORDER BY c.date_of_incident DESC
    """, (claimant_id,)).fetchall()

    conn.close()
    return json.dumps({
        "claimant": dict(claimant),
        "total_claims": len(claims),
        "claims": [dict(c) for c in claims],
    }, default=str)


@mcp.tool()
def get_claims_summary() -> str:
    """Get aggregate statistics about all claims: total count, counts by
    status, counts by incident type, average payout, total payout, and
    high-risk claim count."""
    conn = get_db()

    total = conn.execute("SELECT COUNT(*) FROM claims").fetchone()[0]

    by_status = conn.execute("""
        SELECT claim_status, COUNT(*) as count
        FROM claims GROUP BY claim_status ORDER BY count DESC
    """).fetchall()

    by_type = conn.execute("""
        SELECT incident_type, COUNT(*) as count
        FROM claims GROUP BY incident_type ORDER BY count DESC
    """).fetchall()

    avg_cost = conn.execute(
        "SELECT AVG(estimated_repair_cost_gbp) FROM claims"
    ).fetchone()[0]

    total_payout = conn.execute(
        "SELECT SUM(approved_payout_gbp) FROM claims WHERE approved_payout_gbp IS NOT NULL"
    ).fetchone()[0]

    high_risk = conn.execute(
        "SELECT COUNT(*) FROM claims WHERE fraud_risk_score > 0.7"
    ).fetchone()[0]

    by_location = conn.execute("""
        SELECT location, COUNT(*) as count
        FROM claims GROUP BY location ORDER BY count DESC LIMIT 10
    """).fetchall()

    conn.close()
    return json.dumps({
        "total_claims": total,
        "by_status": {r[0]: r[1] for r in by_status},
        "by_incident_type": {r[0]: r[1] for r in by_type},
        "average_repair_cost_gbp": round(avg_cost, 2) if avg_cost else 0,
        "total_payout_gbp": round(total_payout, 2) if total_payout else 0,
        "high_risk_claims": high_risk,
        "top_locations": {r[0]: r[1] for r in by_location},
    }, default=str)


@mcp.tool()
def run_sql_query(query: str) -> str:
    """Run a read-only SQL SELECT query against the claims database.
    Only SELECT statements are allowed. Tables available: claimants,
    vehicles, policies, claims. Returns results as JSON array.
    Use get_database_schema resource first to understand the schema."""
    query_stripped = query.strip().upper()
    if not query_stripped.startswith("SELECT"):
        return json.dumps({"error": "Only SELECT queries are allowed"})

    forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE"]
    for word in forbidden:
        if word in query_stripped:
            return json.dumps({"error": f"Forbidden operation: {word}"})

    conn = get_db()
    try:
        rows = conn.execute(query).fetchall()
        conn.close()
        return json.dumps([dict(row) for row in rows], default=str)
    except Exception as e:
        conn.close()
        return json.dumps({"error": str(e)})


@mcp.resource("claims://schema")
def get_database_schema() -> str:
    """Returns the full database schema including all tables and columns."""
    conn = get_db()
    tables = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL"
    ).fetchall()
    conn.close()
    return "\n\n".join(row[0] for row in tables)


if __name__ == "__main__":
    mcp.run()
