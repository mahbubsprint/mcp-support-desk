"""The same five lookups, three ways. Run it and compare the timings."""

import asyncio
import time

ORDER_IDS = ["4471", "4472", "4473", "4474", "4475"]


async def fetch(order_id):
    await asyncio.sleep(1)
    return {"id": order_id, "status": "shipped"}


async def fetch_blocking(order_id):
    time.sleep(1)
    return {"id": order_id, "status": "shipped"}


async def one_at_a_time():
    return [await fetch(order_id) for order_id in ORDER_IDS]


async def all_at_once():
    return await asyncio.gather(*(fetch(order_id) for order_id in ORDER_IDS))


async def all_at_once_but_blocking():
    # gather cannot help here: time.sleep freezes the loop, so the other four
    # coroutines never get a turn until this one finishes.
    return await asyncio.gather(*(fetch_blocking(o) for o in ORDER_IDS))


async def main():
    runs = [
        ("one at a time", one_at_a_time),
        ("gather", all_at_once),
        ("gather + time.sleep", all_at_once_but_blocking),
    ]

    for label, run in runs:
        started = time.perf_counter()
        orders = await run()
        print(f"{label:<22} {time.perf_counter() - started:.2f}s   {len(orders)} orders")


asyncio.run(main())
