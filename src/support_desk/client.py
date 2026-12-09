"""A client for the support desk server, with no model involved.

It launches the server as a subprocess, lists what it offers, and calls every
tool directly. Nothing here decides anything - the point is to show the protocol
working without an LLM in the way.

    uv run support-desk-client
"""

import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters

# The server is started with the same interpreter that runs this client, so both
# ends use the same virtual environment without depending on uv being on PATH.
STDIO_SERVER = StdioServerParameters(command=sys.executable, args=["-m", "support_desk"])


def target() -> StdioServerParameters | str:
    """Where to find the server.

    With MCP_URL set, connect to a server already running over HTTP - the
    deployed shape. Without it, launch one as a subprocess over stdio.
    Every call after connecting is identical either way.
    """
    return os.environ.get("MCP_URL") or STDIO_SERVER


def show(label: str, result) -> None:
    """Print one tool result.

    A tool's return value arrives twice: as `structured_content` when the server
    could build it, and always as a text block. The text is JSON for these tools,
    so it is parsed back rather than printed as an escaped string.
    """
    payload = result.structured_content
    if payload is None:
        text = "\n".join(b.text for b in result.content if b.type == "text")
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            payload = text

    print(f"  {label}")
    rendered = json.dumps(payload, indent=2) if isinstance(payload, dict) else str(payload)
    for line in rendered.splitlines():
        print(f"      {line}")


async def main() -> None:
    server = target()
    via = server if isinstance(server, str) else "stdio subprocess"

    async with Client(server) as client:
        print(f"connected to {client.server_info.name} {client.server_info.version} via {via}\n")

        tools = await client.list_tools()
        print(f"{len(tools.tools)} tools:")
        for tool in tools.tools:
            args = ", ".join(tool.input_schema["properties"])
            print(f"  {tool.name}({args})")

        print("\na ticket that can be refunded:")
        show("lookup_order 4471", await client.call_tool("lookup_order", {"order_id": "4471"}))
        show(
            "check_return_eligibility 4471",
            await client.call_tool("check_return_eligibility", {"order_id": "4471"}),
        )
        show(
            "issue_refund 4471",
            await client.call_tool(
                "issue_refund",
                {"order_id": "4471", "reason": "arrived with a cracked base"},
            ),
        )

        print("\na ticket that cannot be judged automatically:")
        show(
            "check_return_eligibility 4492",
            await client.call_tool("check_return_eligibility", {"order_id": "4492"}),
        )
        show(
            "escalate_ticket 4492",
            await client.call_tool(
                "escalate_ticket",
                {"order_id": "4492", "reason": "no region recorded, cannot identify a policy"},
            ),
        )

        print("\nan order id that does not exist:")
        show("lookup_order 9999", await client.call_tool("lookup_order", {"order_id": "9999"}))

        print("\nresources:")
        for resource in (await client.list_resources()).resources:
            print(f"  {resource.uri}  {resource.name}")
        for template in (await client.list_resource_templates()).resource_templates:
            print(f"  {template.uri_template}  {template.name}  (template)")

        overview = await client.read_resource("policy://returns")
        print("\n  policy://returns")
        for line in overview.contents[0].text.splitlines():
            print(f"      {line}")

        uk = await client.read_resource("policy://uk")
        print("\n  policy://uk")
        for line in uk.contents[0].text.splitlines()[:6]:
            print(f"      {line}")
        print("      ...")

        print("\nprompts:")
        for prompt in (await client.list_prompts()).prompts:
            args = ", ".join(a.name for a in prompt.arguments or [])
            print(f"  {prompt.name}({args})  {prompt.title or ''}")

        filled = await client.get_prompt(
            "handle_ticket",
            {"customer_message": "order 4471, the kettle came with a crack. can I get a refund?"},
        )
        print("\n  handle_ticket, filled in:")
        for message in filled.messages:
            print(f"    [{message.role}]")
            for line in message.content.text.splitlines():
                print(f"      {line}")


def run() -> None:
    asyncio.run(main())


if __name__ == "__main__":
    run()
