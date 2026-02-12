"""Test all 3 MCP servers by connecting as a client and calling each tool."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_server(name: str, script: str, test_calls: list):
    """Connect to an MCP server and run test tool calls."""
    print(f"\n{'='*50}")
    print(f"  Testing: {name}")
    print(f"{'='*50}")

    server_path = str(Path(__file__).parent.parent / script)
    python_exe = str(Path(__file__).parent.parent / "venv" / "Scripts" / "python.exe")

    params = StdioServerParameters(command=python_exe, args=[server_path])

    async with stdio_client(params) as transport:
        async with ClientSession(transport[0], transport[1]) as session:
            await session.initialize()

            # List tools
            tools = await session.list_tools()
            tool_names = [t.name for t in tools.tools]
            print(f"\n  Tools available: {tool_names}")

            # Run test calls
            for tool_name, args, description in test_calls:
                print(f"\n  [{tool_name}] {description}")
                try:
                    result = await session.call_tool(tool_name, arguments=args)
                    text = result.content[0].text if result.content else "No result"
                    # Parse and pretty-print if JSON
                    try:
                        data = json.loads(text)
                        if isinstance(data, list):
                            print(f"    Returned {len(data)} records")
                        elif isinstance(data, dict):
                            for key in list(data.keys())[:5]:
                                val = data[key]
                                if isinstance(val, (list, dict)):
                                    print(f"    {key}: ({type(val).__name__}, {len(val)} items)")
                                else:
                                    print(f"    {key}: {val}")
                    except json.JSONDecodeError:
                        print(f"    {text[:200]}")
                    print(f"    PASS")
                except Exception as e:
                    print(f"    FAIL: {e}")


async def main():
    print("MCP Server Tests")
    print("=" * 50)

    # Test Claims DB Server
    await test_server(
        "Claims Database Server",
        "mcp_servers/claims_db_server.py",
        [
            ("get_claims_summary", {}, "Get aggregate statistics"),
            ("search_claims", {"status": "Open", "limit": 3}, "Search open claims"),
            ("get_claim_details", {"claim_id": "CLM-0001"}, "Get claim CLM-0001 details"),
            ("get_claimant_history", {"claimant_id": "CLT-0001"}, "Get claimant CLT-0001 history"),
            ("run_sql_query", {"query": "SELECT COUNT(*) as total FROM claims"}, "Run custom SQL"),
        ],
    )

    # Test Document Server
    await test_server(
        "Document Store Server",
        "mcp_servers/document_server.py",
        [
            ("list_claim_documents", {"claim_id": "CLM-0001"}, "List CLM-0001 documents"),
            ("read_document", {"claim_id": "CLM-0001", "document_type": "claim_form"}, "Read CLM-0001 claim form"),
            ("search_documents", {"keyword": "whiplash", "limit": 3}, "Search for 'whiplash'"),
        ],
    )

    # Test Analytics Server
    await test_server(
        "Analytics Engine Server",
        "mcp_servers/analytics_server.py",
        [
            ("calculate_fraud_risk", {"claim_id": "CLM-0001"}, "Fraud risk for CLM-0001"),
            ("get_high_risk_claims", {"threshold": 0.7, "limit": 5}, "High risk claims"),
            ("get_portfolio_analytics", {}, "Portfolio analytics"),
            ("compare_claim_to_benchmarks", {"claim_id": "CLM-0001"}, "Benchmark comparison"),
            ("predict_claim_cost", {
                "incident_type": "Collision",
                "vehicle_make": "Ford",
                "vehicle_year": 2020,
                "vehicle_value_gbp": 15000,
                "injury_claimed": False,
            }, "Predict collision cost for Ford"),
        ],
    )

    print(f"\n{'='*50}")
    print("  All tests complete!")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    asyncio.run(main())
