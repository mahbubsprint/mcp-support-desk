"""Orders, refunds and escalations.

Everything that talks to Postgres lives here, so the tools in server.py never see
a connection or a query. Swapping this module for a call to a real orders service
would leave every tool signature unchanged.
"""

import os
from decimal import Decimal

import asyncpg

ORDER_COLUMNS = """
    id, customer_name, item, amount, currency, region,
    status, faulty, ordered_at, shipped_at
"""


class OrderNotFound(Exception):
    pass


def _order(row: asyncpg.Record) -> dict:
    """Turn a row into something that survives JSON.

    amount is numeric in Postgres and arrives as a Decimal, which json cannot
    serialise. Money stays Decimal for any arithmetic; it becomes a float only
    here, at the edge, on its way out of the process.
    """
    order = dict(row)
    order["amount"] = float(order["amount"])
    for field in ("ordered_at", "shipped_at"):
        if order[field] is not None:
            order[field] = order[field].isoformat()
    return order


class Store:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    @classmethod
    async def connect(cls, dsn: str | None = None) -> "Store":
        dsn = dsn or os.environ["DATABASE_URL"]
        # A pool rather than a connection per call. Each tool invocation is its own
        # request, and opening a fresh connection for every one would cost more
        # than the query.
        pool = await asyncpg.create_pool(dsn, min_size=1, max_size=5)
        return cls(pool)

    async def close(self) -> None:
        await self._pool.close()

    async def get_order(self, order_id: str) -> dict:
        row = await self._pool.fetchrow(
            f"select {ORDER_COLUMNS} from orders where id = $1", order_id
        )
        if row is None:
            raise OrderNotFound(f"No order with id {order_id!r}")
        return _order(row)

    async def get_refund(self, order_id: str) -> dict | None:
        row = await self._pool.fetchrow(
            "select order_id, amount, reason, refunded_at from refunds where order_id = $1",
            order_id,
        )
        if row is None:
            return None
        return {
            "order_id": row["order_id"],
            "amount": float(row["amount"]),
            "reason": row["reason"],
            "refunded_at": row["refunded_at"].isoformat(),
        }

    async def record_refund(self, order_id: str, amount: float, reason: str) -> dict:
        """Write a refund, or return the existing one if the order already has it.

        The refunds table is keyed on order_id, so a duplicate cannot be written
        even if a tool is called twice. `on conflict do nothing` turns that from an
        exception into an ordinary answer.
        """
        row = await self._pool.fetchrow(
            """
            insert into refunds (order_id, amount, reason)
            values ($1, $2, $3)
            on conflict (order_id) do nothing
            returning order_id, amount, reason, refunded_at
            """,
            order_id,
            Decimal(str(amount)),
            reason,
        )
        if row is None:
            existing = await self.get_refund(order_id)
            return {"created": False, "refund": existing}
        return {
            "created": True,
            "refund": {
                "order_id": row["order_id"],
                "amount": float(row["amount"]),
                "reason": row["reason"],
                "refunded_at": row["refunded_at"].isoformat(),
            },
        }

    async def record_escalation(self, order_id: str, reason: str) -> dict:
        row = await self._pool.fetchrow(
            """
            insert into escalations (order_id, reason)
            values ($1, $2)
            returning id, order_id, reason, raised_at
            """,
            order_id,
            reason,
        )
        return {
            "id": row["id"],
            "order_id": row["order_id"],
            "reason": row["reason"],
            "raised_at": row["raised_at"].isoformat(),
        }
