"""MCP server for the support desk.

    uv run mcp dev src/support_desk/server.py   open the Inspector
    uv run support-desk                         run it over stdio, as a client would
"""

import textwrap
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError

from support_desk.calllog import logged
from support_desk.eligibility import RETURN_WINDOWS, assess_return
from support_desk.policies import UnknownRegion, available_regions, load_policy
from support_desk.store import OrderNotFound, Store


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
    # An explicit path, not a search from the working directory. A client starts
    # this server from wherever it happens to be, and Claude Desktop's working
    # directory is not the project, so a bare load_dotenv() would find nothing
    # and the pool would fail with a connection error that says nothing useful.
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    store = await Store.connect()
    try:
        yield Services(store=store)
    finally:
        await store.close()


mcp = MCPServer("support-desk", version=version("mcp-support-desk"), lifespan=lifespan)


@mcp.tool()
@logged
async def lookup_order(order_id: str, ctx: Context) -> dict:
    """Look up a single customer order by its order id.

    Returns the customer name, item, amount, currency, region, status, whether the
    item was reported faulty, and the order and shipping dates.

    Call this first whenever a customer mentions an order number. Everything else
    about a ticket - whether it can be returned, what to refund - depends on what
    this returns.
    """
    store = ctx.request_context.lifespan_context.store
    try:
        return await store.get_order(order_id)
    except OrderNotFound as exc:
        # ToolError reaches the model as readable text. Letting OrderNotFound
        # escape would show it "Error executing tool lookup_order" instead, and
        # it would have no idea the id was simply wrong.
        raise ToolError(str(exc)) from exc


@mcp.tool()
@logged
async def check_return_eligibility(order_id: str, ctx: Context) -> dict:
    """Decide whether an order can still be returned under its region's policy.

    Returns `eligible`, a plain-English `reason`, how many days ago the order
    shipped, the window that applied, and the amount that would be refundable.

    Call this before issuing any refund. It also reports `needs_human: true` for
    an order it cannot judge - usually because no region is recorded, so no policy
    can be identified. Escalate those rather than guessing; the windows differ by
    weeks between regions.
    """
    store = ctx.request_context.lifespan_context.store
    try:
        order = await store.get_order(order_id)
    except OrderNotFound as exc:
        raise ToolError(str(exc)) from exc

    # The tool fetches; assess_return decides. No rule lives in this function.
    return assess_return(order, await store.get_refund(order_id))


@mcp.tool()
@logged
async def issue_refund(order_id: str, reason: str, ctx: Context) -> dict:
    """Refund an order, if its region's returns policy still allows it.

    `reason` is the customer's own words, recorded against the refund.

    There is no amount to supply: the full price of the order is refunded, and
    the figure comes from the order itself.

    The policy is checked again here, so calling this without first calling
    check_return_eligibility cannot pay out something the policy refuses. A
    refusal comes back as `refunded: false` with the reason, which is an answer
    for the customer rather than a failure.
    """
    store = ctx.request_context.lifespan_context.store
    try:
        order = await store.get_order(order_id)
    except OrderNotFound as exc:
        raise ToolError(str(exc)) from exc

    verdict = assess_return(order, await store.get_refund(order_id))
    if not verdict["eligible"]:
        return {
            "refunded": False,
            "order_id": order_id,
            "reason": verdict["reason"],
            "needs_human": verdict["needs_human"],
        }

    result = await store.record_refund(order_id, verdict["refundable_amount"], reason)
    return {
        "refunded": result["created"],
        "order_id": order_id,
        "amount": result["refund"]["amount"],
        "currency": order["currency"],
        "customer_name": order["customer_name"],
        "reason": reason if result["created"] else "This order was already refunded.",
    }


@mcp.tool()
@logged
async def escalate_ticket(order_id: str, reason: str, ctx: Context) -> dict:
    """Hand an order to a human colleague, with a note explaining why.

    Use this whenever the right answer is not clear: check_return_eligibility
    reported `needs_human`, the customer disputes what the policy says, or the
    request is something these tools do not cover - a partial refund, a
    replacement, a complaint about delivery.

    Escalating is not a failure. It is the correct outcome for anything that
    should not be decided automatically, and it is always better than guessing
    at something that moves money.
    """
    store = ctx.request_context.lifespan_context.store
    try:
        order = await store.get_order(order_id)
    except OrderNotFound as exc:
        raise ToolError(str(exc)) from exc

    escalation = await store.record_escalation(order_id, reason)
    return {
        "escalated": True,
        "ticket": escalation["id"],
        "order_id": order_id,
        "customer_name": order["customer_name"],
        "reason": reason,
    }


@mcp.resource("policy://returns", mime_type="text/markdown")
def returns_overview() -> str:
    """Which regions have a returns policy, and the window each one allows.

    A direct resource rather than a tool: it is short, it is the same for every
    ticket, and there is nothing for the model to decide in fetching it. Making
    it a tool would add a choice that can go wrong, for no benefit.
    """
    lines = ["# Return windows by region", ""]
    for region in sorted(RETURN_WINDOWS):
        windows = RETURN_WINDOWS[region]
        lines.append(
            f"- **{region.upper()}** — {windows['standard']} days from dispatch, "
            f"{windows['faulty']} days for a faulty item. "
            f"Full policy: `policy://{region}`"
        )
    lines += [
        "",
        "These are the windows the tools apply. The full text of each policy is a",
        "separate resource, one per region.",
    ]
    return "\n".join(lines)


@mcp.resource("policy://{region}", mime_type="text/plain")
def returns_policy(region: str) -> str:
    """The full returns policy for one region: uk, eu or us.

    A template rather than three separate resources, because the region comes
    from the order being discussed. The client reads the one that applies.
    """
    try:
        return load_policy(region)
    except UnknownRegion as exc:
        raise ResourceNotFoundError(str(exc)) from exc


@mcp.prompt(title="Handle a returns ticket")
def handle_ticket(customer_message: str) -> str:
    """The team's standard way of working a returns enquiry.

    A prompt rather than a tool, because a person starts this. The agent picks it
    from the menu, pastes in what the customer wrote, and the workflow is the
    same every time - which is the point of having it written down once.
    """
    return textwrap.dedent(
        f"""
        A customer has written in about a return. Work it the way we always do.

        1. Find the order number in their message. If there isn't one, ask for it
           and stop - don't guess from the item or the name.
        2. Look the order up.
        3. Check whether it can still be returned. Read the policy for that
           order's region if you need the wording.
        4. Then one of:
           - it can be returned: issue the refund, using the customer's own words
             as the reason
           - it can't: tell them plainly why, quoting the window that applied
           - the check says a person is needed: escalate, and say so

        Never decide a refund without checking eligibility first, and never work
        out an amount yourself - the refund tool takes the figure from the order.

        Write the reply as something the customer could read: no order status
        codes, no policy jargon, and give the actual dates.

        The customer's message:

        {customer_message}
        """
    ).strip()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
