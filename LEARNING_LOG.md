# Learning log

One line per step, written as I go. Reflection at the bottom, written at the end.

| Date | Step | What happened |
|---|---|---|
| 2026-12-08 | 0a — bridge check | Probed the Claude Code CLI (2.1.304, native Windows install) with the exact flag set the bridge uses. All accepted, `structured_output` returns correctly. Then found the `claude_call.py` we were given is an older snapshot: it hardcodes `cwd="/tmp"`, which does not exist on Windows, so it fails before `claude` runs. The team fixed this upstream in November. Requested the current `tools/claude/` rather than forking it here. |
| 2026-12-08 | 0b — project skeleton | `uv init`, Python 3.12, `mcp` pinned to `>=2.3,<3`. Dropped the `src/` package layout for a flat one — an MCP server is a script launched by path, and the extra indirection would not earn its place. `.gitignore` covers `.env` and `logs/` before the first commit. Wrote `docs/bridge.md`. |
| 2026-12-08 | 1 — async warm-up | The prerequisite the guideline flags. Wrote `learn/async_demo.py`: five one-second lookups, serial 5.03s, `asyncio.gather` 1.01s, and `gather` with `time.sleep` instead of `await asyncio.sleep` back to 5.00s. The third case is the one worth having seen — blocking inside a coroutine freezes the whole event loop, `gather` cannot help, and nothing warns you. |

| 2026-12-08 | 2 — data layer | Postgres in Docker instead of JSON files. Two reasons: reading a JSON file inside `async def` is blocking I/O, which is exactly the bug lesson 4 warned about, and a real driver makes the async work real. Twelve seeded orders, five awkward on purpose. Policies are PDFs read with pypdf and cached per region. Idempotency is a primary key on `refunds.order_id` rather than a check in Python, so a second refund cannot be written even if a tool asks twice. |

## Reflection

*Three paragraphs — what worked, what failed, and a BJIT adoption idea. Written once
the build is finished, so it describes what actually happened rather than what I
expected.*
