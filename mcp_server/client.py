
import sys
from pathlib import Path
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools


PROJECT_ROOT = Path(__file__).resolve().parent.parent


async def get_mcp_tools(stack: AsyncExitStack):
    """Create a persistent MCP session for the current agent request."""

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.server"],
        cwd=str(PROJECT_ROOT)
    )

    # Start MCP server process and keep its streams open
    read_stream, write_stream = await stack.enter_async_context(
        stdio_client(server_params)
    )

    # Create and initialize MCP session
    session = await stack.enter_async_context(
        ClientSession(read_stream, write_stream)
    )

    await session.initialize()

    # Load tools using the active session
    tools = await load_mcp_tools(
        session,
        server_name="study_assistant"
    )

    return tools

