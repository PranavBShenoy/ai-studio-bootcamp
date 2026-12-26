import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.server"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_resp = await session.list_tools()
            print("=== Discovered MCP Tools ===")
            for t in tools_resp.tools:
                first_line = (t.description or "").splitlines()[0] if t.description else ""
                print(f"- {t.name}: {first_line}")

            print("\n=== Calling search_manuals ===")
            res_search = await session.call_tool("search_manuals", {"query": "motherboard warranty"})
            print(res_search.content[0].text)

            print("\n=== Calling create_service_ticket ===")
            res_ticket = await session.call_tool(
                "create_service_ticket",
                {
                    "customer_name": "Coastal IT Hub",
                    "issue_summary": "Motherboard DOA within 3 days of invoice; requesting RMA.",
                    "priority": "HIGH",
                    "category": "RMA",
                },
            )
            print(res_ticket.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
