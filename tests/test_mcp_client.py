
import asyncio

from mcp_server.client import get_mcp_tools


async def main():

    print("Connecting to MCP Server...")

    tools = await get_mcp_tools()

    print("\nMCP CONNECTION SUCCESSFUL!")
    print("\nAvailable MCP Tools:")

    for tool in tools:
        print("-", tool.name)
        print("  Description:", tool.description)


if __name__ == "__main__":
    asyncio.run(main())
