# MCP Agentic AI System — Insurance Claims

An AI-powered insurance claims analysis system built with **Model Context Protocol (MCP)**, **Claude API**, and **Streamlit**. The system uses an autonomous AI agent that connects to multiple data sources via MCP servers to answer natural language questions about motor insurance claims, detect fraud, and provide portfolio analytics.

## Architecture

```
User (Streamlit Chat UI)
        │
        ▼
┌─────────────────────────────┐
│   Agent Orchestrator        │
│   (Claude API + Tool Use)   │
│   Autonomous decision-making│
└──────┬──────┬──────┬────────┘
       │      │      │
       ▼      ▼      ▼
┌──────────┐ ┌──────────┐ ┌──────────┐
│ MCP      │ │ MCP      │ │ MCP      │
│ Server 1 │ │ Server 2 │ │ Server 3 │
│ Claims   │ │ Document │ │Analytics │
│ Database │ │ Store    │ │ Engine   │
│ (SQLite) │ │ (Files)  │ │ (Fraud)  │
└──────────┘ └──────────┘ └──────────┘
```

## Key Features

- **3 MCP Servers** exposing 13 tools across database, document, and analytics domains
- **Autonomous AI Agent** that decides which tools to call based on the question
- **Multi-step Reasoning** — agent chains multiple tool calls for complex queries
- **Fraud Risk Scoring** with 5 weighted factors and explainable breakdowns
- **Interactive Dashboard** with KPIs, charts, and a natural language chat interface
- **500 Synthetic UK Motor Insurance Claims** with realistic fraud signals

## Tech Stack

| Component | Technology |
|-----------|-----------|
| AI Agent | Claude API (Anthropic) |
| Protocol | Model Context Protocol (MCP) |
| Database | SQLite |
| Backend | Python, FastMCP |
| Dashboard | Streamlit, Plotly |
| Data | Faker, Pandas, NumPy |

## Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/Purple954/mcp-agentic-ai.git
cd mcp-agentic-ai
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-api03-...
```

Get your key at: https://console.anthropic.com/

### 3. Generate Data

```bash
python setup_data.py
```

This creates:
- SQLite database with 300 claimants, 350 vehicles, 400 policies, 500 claims
- 1,100+ claim document files (claim forms, damage reports, cost estimates)

### 4. Verify Setup

```bash
python check_setup.py
```

### 5. Run Dashboard

```bash
streamlit run dashboard/app.py
```

### 6. Test Agent (CLI)

```bash
python -m agent.orchestrator
```

## MCP Servers

### Server 1: Claims Database
| Tool | Description |
|------|-------------|
| `search_claims` | Filter claims by status, type, amount, claimant, location |
| `get_claim_details` | Full claim details with policy, vehicle, claimant info |
| `get_claimant_history` | All claims for a specific person |
| `get_claims_summary` | Aggregate portfolio statistics |
| `run_sql_query` | Run custom read-only SQL queries |

### Server 2: Document Store
| Tool | Description |
|------|-------------|
| `list_claim_documents` | List documents for a specific claim |
| `read_document` | Read full text of a claim form, damage report, or cost estimate |
| `search_documents` | Search across all documents for keywords |

### Server 3: Analytics Engine
| Tool | Description |
|------|-------------|
| `calculate_fraud_risk` | Detailed fraud assessment with 5 weighted risk factors |
| `get_high_risk_claims` | Claims above a fraud risk threshold |
| `get_portfolio_analytics` | Loss ratio, trends, geographic analysis |
| `compare_claim_to_benchmarks` | Outlier detection against portfolio averages |
| `predict_claim_cost` | Cost prediction based on historical data |

## Example Agent Interactions

**Simple query:**
> "How many claims are currently open?"
> → Agent calls `get_claims_summary` → returns count

**Multi-step fraud analysis:**
> "Is claim CLM-0042 suspicious?"
> → Agent calls `get_claim_details("CLM-0042")`
> → Agent calls `calculate_fraud_risk("CLM-0042")`
> → Agent calls `read_document("CLM-0042", "claim_form")`
> → Synthesises findings into a risk assessment

**Complex query:**
> "Find claimants with more than 3 claims and check their fraud risk"
> → Agent calls `run_sql_query` to find repeat claimants
> → Agent calls `get_claimant_history` for each
> → Agent calls `calculate_fraud_risk` for flagged claims
> → Returns a prioritised investigation list

## Fraud Risk Scoring

The analytics engine scores claims on 5 weighted factors:

| Factor | Weight | High Risk Signal |
|--------|--------|-----------------|
| Claim Frequency | 25% | 3+ claims from same claimant |
| Cost-to-Value Ratio | 25% | Repair cost >70% of vehicle value |
| Policy Age | 20% | Claim within 60 days of policy start |
| Reporting Delay | 15% | Reported >7 days after incident |
| Injury Claimed | 15% | Personal injury claimed |

## Project Structure

```
mcp-agentic-ai/
├── setup_data.py              # Data generator (run once)
├── check_setup.py             # Setup validation
├── mcp_servers/
│   ├── claims_db_server.py    # MCP Server 1: SQLite database
│   ├── document_server.py     # MCP Server 2: File system
│   └── analytics_server.py    # MCP Server 3: Fraud scoring
├── agent/
│   ├── orchestrator.py        # Claude API agentic loop + MCP client
│   └── tool_definitions.py    # MCP → Claude tool format converter
├── dashboard/
│   ├── app.py                 # Streamlit entry point
│   ├── views/
│   │   ├── dashboard_page.py  # KPIs + charts
│   │   ├── chat_page.py       # AI chat interface
│   │   └── explorer_page.py   # Filterable claims table
│   └── components/
│       └── charts.py          # Plotly chart helpers
└── tests/
    └── test_mcp_servers.py    # MCP server integration tests
```

## License

MIT
