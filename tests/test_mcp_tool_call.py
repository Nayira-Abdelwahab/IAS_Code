
import asyncio

from mcp_server.client import get_mcp_tools


async def main():

    print("Connecting to MCP Server...", flush=True)

    tools = await get_mcp_tools()

    print("Connected successfully!", flush=True)

    search_tool = next(
        tool for tool in tools
        if tool.name == "search_study_material_mcp"
    )

    lecture = "Cloud Computing Lec6.pdf"

    print(f"\nSearching only in: {lecture}", flush=True)

    result = await search_tool.ainvoke({
        "question": "What is virtualization?",
        "lecture_name": lecture
    })

    print("\nSEARCH RESULT:", flush=True)
    print(result, flush=True)

    # Extract text returned by MCP
    if isinstance(result, list):
        result_text = "\n".join(
            item.get("text", "")
            for item in result
            if isinstance(item, dict)
        )
    else:
        result_text = str(result)

    # Verify search results
    if "Study material search failed:" in result_text:
        print("\nTEST FAILED: Search returned an error.")

    elif "No relevant information was found" in result_text:
        print("\nTEST FAILED: No results found.")

    else:
        sources = [
            line.replace("Source: ", "").strip()
            for line in result_text.splitlines()
            if line.startswith("Source: ")
        ]

        if sources and all(source == lecture for source in sources):
            print("\nTEST PASSED: All results belong to the selected lecture!")
        else:
            print("\nTEST FAILED: Results contain another lecture.")
            print("Found sources:", sources)


if __name__ == "__main__":
    asyncio.run(main())
