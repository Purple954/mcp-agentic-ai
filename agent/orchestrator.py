"""
Agent Orchestrator: Connects to MCP servers and runs Claude API agentic loop.

This is the core of the system. It:
1. Launches all 3 MCP servers as subprocesses (stdio transport)
2. Connects to each via MCP client
3. Gathers all available tools from all servers
4. Sends user queries to Claude with tools
5. Routes tool calls to the correct MCP server
6. Repeats until Claude produces a final answer
"""

import os
import json
import asyncio
from pathlib import Path
from contextlib import AsyncExitStack

import anthropic
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent.tool_definitions import mcp_tools_to_claude_format

# Load API key
load_dotenv(Path(__file__).parent.parent / ".env")

BASE_DIR = Path(__file__).parent.parent

SYSTEM_PROMPT = """You are an expert UK motor insurance claims analyst AI assistant.
You have access to tools that let you:
- Query the claims database (search, filter, get details, run SQL)
- Read claim documents (claim forms, damage reports, cost estimates)
- Run analytics (fraud risk scoring, portfolio stats, cost prediction, benchmarking)

When answering questions:
1. Use the appropriate tools to gather data before responding
2. For questions about specific claims, get the full details first
3. For fraud analysis, use both the fraud risk calculator and document review
4. Always cite specific data from tool results in your answers
5. If a question requires multiple steps, plan your approach and use tools sequentially
6. Present numbers with GBP formatting for monetary values
7. Be concise but thorough — provide actionable insights
8. When comparing claims, use benchmark tools to provide context
"""


class AgentOrchestrator:
    """Connects to multiple MCP servers and orchestrates Claude API tool use."""

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        self.client = anthropic.Anthropic()
        self.model = model
        self.sessions: dict[str, ClientSession] = {}
        self.tool_to_server: dict[str, str] = {}
        self.claude_tools: list[dict] = []
        self.exit_stack = AsyncExitStack()
        self._connected = False

    async def connect(self):
        """Launch and connect to all 3 MCP servers."""
        if self._connected:
            return

        python_exe = str(BASE_DIR / "venv" / "Scripts" / "python.exe")

        servers = {
            "claims_db": str(BASE_DIR / "mcp_servers" / "claims_db_server.py"),
            "documents": str(BASE_DIR / "mcp_servers" / "document_server.py"),
            "analytics": str(BASE_DIR / "mcp_servers" / "analytics_server.py"),
        }

        for name, script in servers.items():
            params = StdioServerParameters(
                command=python_exe,
                args=[script],
            )
            transport = await self.exit_stack.enter_async_context(
                stdio_client(params)
            )
            read_stream, write_stream = transport
            session = await self.exit_stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )
            await session.initialize()
            self.sessions[name] = session

            # Get tools and map them
            tools_response = await session.list_tools()
            claude_formatted = mcp_tools_to_claude_format(tools_response.tools)
            for tool_def in claude_formatted:
                self.tool_to_server[tool_def["name"]] = name
            self.claude_tools.extend(claude_formatted)

        self._connected = True
        print(f"Connected to {len(self.sessions)} MCP servers, {len(self.claude_tools)} tools available")

    async def process_query(self, user_query: str, history: list | None = None) -> str:
        """Process a natural language query through the agentic loop.

        Args:
            user_query: The user's question in natural language
            history: Optional conversation history (list of message dicts)

        Returns:
            The agent's final text response
        """
        if not self._connected:
            await self.connect()

        messages = list(history) if history else []
        messages.append({"role": "user", "content": user_query})

        max_iterations = 10
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=self.claude_tools,
                messages=messages,
            )

            # Add assistant response to history
            messages.append({"role": "assistant", "content": response.content})

            # If no tool use, we have the final answer
            if response.stop_reason != "tool_use":
                return "".join(
                    block.text for block in response.content
                    if hasattr(block, "text")
                )

            # Handle tool calls
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    tool_name = block.name
                    tool_input = block.input

                    # Route to correct MCP server
                    server_name = self.tool_to_server.get(tool_name)
                    if not server_name:
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps({"error": f"Unknown tool: {tool_name}"}),
                        })
                        continue

                    session = self.sessions[server_name]
                    try:
                        result = await session.call_tool(tool_name, arguments=tool_input)
                        result_text = (
                            result.content[0].text
                            if result.content
                            else "No result returned"
                        )
                    except Exception as e:
                        result_text = json.dumps({"error": str(e)})

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text,
                    })

            messages.append({"role": "user", "content": tool_results})

        return "I reached the maximum number of tool calls. Please try a more specific question."

    async def cleanup(self):
        """Close all MCP server connections."""
        await self.exit_stack.aclose()
        self._connected = False


async def main():
    """Interactive CLI for testing the agent."""
    agent = AgentOrchestrator()
    await agent.connect()

    print("\nInsurance Claims AI Agent")
    print("Type your question (or 'quit' to exit)\n")

    while True:
        try:
            query = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not query or query.lower() in ("quit", "exit", "q"):
            break

        print("Agent: Thinking...")
        response = await agent.process_query(query)
        print(f"Agent: {response}\n")

    await agent.cleanup()
    print("Goodbye!")


if __name__ == "__main__":
    asyncio.run(main())
