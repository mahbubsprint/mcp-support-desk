"""One line per tool call, appended to logs/calls.jsonl.

Written for two reasons. Something has to answer "why did it do that?" after a
demo, and a transcript is the only honest answer. And the tool-selection
measurement needs a record of which tool actually fired for which message.

JSON Lines rather than one JSON document: appending a line is cheap and never
rewrites what is already there, so a crash mid-call loses that line and nothing
else.

Never log a customer's message or a refund reason. The arguments recorded are
order ids and tool names, which are enough to follow a decision without putting
anything a customer wrote into a file that gets committed.
"""

import functools
import json
import time
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOG = Path(__file__).resolve().parents[2] / "logs" / "calls.jsonl"

# Arguments worth keeping. Anything else - a reason, a customer message - is
# recorded by name only.
SAFE_ARGS = {"order_id", "region"}

# Not an argument the model supplies, so not worth reporting as withheld.
PLUMBING = {"ctx"}


def record(tool: str, arguments: dict, started: float, outcome: str, detail: str = "") -> None:
    entry = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool": tool,
        "args": {k: v for k, v in arguments.items() if k in SAFE_ARGS},
        "withheld": sorted(k for k in arguments if k not in SAFE_ARGS | PLUMBING),
        "ms": round((time.perf_counter() - started) * 1000),
        "outcome": outcome,
        "detail": detail,
    }
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def logged(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Record every call to a tool, whether it succeeds or not.

    A decorator rather than three lines repeated in each tool, so there is one
    place to change when the log format does, and no tool can be added without
    it by forgetting.

    functools.wraps matters more than usual here: the SDK builds a tool's input
    schema by inspecting the function's signature, and without it the wrapper's
    (*args, **kwargs) would be what it saw.
    """

    @functools.wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        started = time.perf_counter()
        try:
            result = await fn(*args, **kwargs)
        except Exception as exc:
            record(fn.__name__, kwargs, started, "error", str(exc))
            raise
        # A refusal is not an error, but it is the thing worth finding later.
        outcome = "refused" if result.get("refunded") is False else "ok"

        # Only record a reason the server worked out. When the caller supplied
        # one it is the customer's own words coming straight back, and writing
        # that to a file would undo withholding it from `args` a line earlier.
        detail = "" if "reason" in kwargs else str(result.get("reason", ""))[:120]

        record(fn.__name__, kwargs, started, outcome, detail)
        return result

    return wrapper


def read() -> list[dict]:
    if not LOG.exists():
        return []
    with LOG.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
