import asyncio
import sys
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from src.config import ROOT, TOOL_TIMEOUT


def _simplify(schema: dict) -> dict:
    """Aplatit les anyOf [X, null] et retire les titres, pour les modèles stricts."""
    if isinstance(schema, dict):
        if "anyOf" in schema:
            options = [o for o in schema["anyOf"] if o.get("type") != "null"]
            if options:
                merged = {k: v for k, v in schema.items() if k != "anyOf"}
                merged.update(options[0])
                schema = merged
        return {k: _simplify(v) for k, v in schema.items() if k != "title"}
    if isinstance(schema, list):
        return [_simplify(v) for v in schema]
    return schema


class McpBridge:
    async def __aenter__(self):
        self._stack = AsyncExitStack()
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "src.mcp_server.server"], cwd=str(ROOT))
        read, write = await self._stack.enter_async_context(stdio_client(params))
        self.session = await self._stack.enter_async_context(ClientSession(read, write))
        await self.session.initialize()
        listed = await self.session.list_tools()
        self.tools = [{
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description or "",
                "parameters": _simplify(t.inputSchema),
            },
        } for t in listed.tools]
        self.names = {t.name for t in listed.tools}
        return self

    async def __aexit__(self, *exc):
        await self._stack.aclose()

    async def call(self, name: str, args: dict) -> str:
        res = await asyncio.wait_for(self.session.call_tool(name, args), TOOL_TIMEOUT)
        text = "\n".join(c.text for c in res.content if getattr(c, "text", None))
        return f"Erreur outil : {text}" if res.isError else text
