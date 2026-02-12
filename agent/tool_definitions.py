"""Convert MCP tool listings to Claude API tool format."""


def mcp_tools_to_claude_format(mcp_tools) -> list[dict]:
    """Convert MCP tool list to Claude API tools format.

    Args:
        mcp_tools: List of MCP Tool objects from session.list_tools()

    Returns:
        List of tool definitions in Claude API format
    """
    claude_tools = []
    for tool in mcp_tools:
        claude_tools.append({
            "name": tool.name,
            "description": tool.description or "",
            "input_schema": tool.inputSchema,
        })
    return claude_tools
