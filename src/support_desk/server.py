"""MCP server for the support desk.

    uv run mcp dev src/support_desk/server.py   open the Inspector
    uv run support-desk                         run it over stdio, as a client would
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

from support_desk.store import Store


@dataclass
class Services:
    store: Store


@asynccontextmanager
async def lifespan(_: MCPServer) -> AsyncIterator[Services]:
    """Open the database pool when the server starts, close it when it stops.

    A pool opened at import time would connect even when the module is only
    being inspected, and nothing would ever close it. The client owns the
    server's lifetime, so the server has to be told when to let go.
    """
    load_dotenv()
    store = await Store.connect()
    try:
        yield Services(store=store)
    finally:
        await store.close()


mcp = MCPServer("support-desk", lifespan=lifespan)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
