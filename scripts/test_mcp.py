import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent

TESTS = [
    ("calculate", {"expression": "1450 * 12"}),
    ("calculate", {"expression": "__import__('os').system('dir')"}),
    ("calculate", {"expression": "10 / 0"}),
    ("db_schema", {}),
    ("query_db", {"sql": "SELECT COUNT(*) AS n FROM employes WHERE departement = ?", "params": ["IT"]}),
    ("query_db", {"sql": "DELETE FROM employes"}),
    ("query_db", {"sql": "SELECT * FROM employes; DROP TABLE employes"}),
    ("fetch_url", {"url": "http://localhost:8000"}),
    ("get_weather", {"city": "Antananarivo"}),
]


async def main():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "src.mcp_server.server"], cwd=str(ROOT))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Outils :", [t.name for t in tools.tools])
            for name, args in TESTS:
                res = await session.call_tool(name, args)
                print(f"\n> {name} {args}\n  {res.content[0].text[:300]}")


asyncio.run(main())
