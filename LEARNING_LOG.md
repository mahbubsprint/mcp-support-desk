# Learning log

One line per step, written as I go. Reflection at the bottom, written at the end.

| Date | Step | What happened |
|---|---|---|
| 2026-12-08 | 0a — bridge check | Probed the Claude Code CLI (2.1.304, native Windows install) with the exact flag set the bridge uses. All accepted, `structured_output` returns correctly. Then found the shared `claude_call.py` hardcodes `cwd="/tmp"`, which does not exist on Windows, so the call fails before `claude` starts. `GET /health` still returned `{"ok": true}` throughout - a health check alone would have reported the bridge as working. |
| 2026-12-09 | 0a — bridge fixed | Patched the three OS-specific lines named in the team's own November fix note: temp folder fallback, `--system-prompt-file` instead of a command-line argument, and `shutil.which` to resolve `claude.exe`. Added UTF-8 on the subprocess and a schema size guard. `POST /generate` now returns a schema-shaped result in about 2 seconds on the subscription, with no API key. The fix note covers a different repository; this copy is FIR's and had not been updated, probably because FIR is developed on macOS where the original works. |
| 2026-12-08 | 0b — project skeleton | `uv init`, Python 3.12, `mcp` pinned to `>=2.3,<3`. Dropped the `src/` package layout for a flat one — an MCP server is a script launched by path, and the extra indirection would not earn its place. `.gitignore` covers `.env` and `logs/` before the first commit. Wrote `docs/bridge.md`. |
| 2026-12-08 | 1 — async warm-up | The prerequisite the guideline flags. Wrote `learn/async_demo.py`: five one-second lookups, serial 5.03s, `asyncio.gather` 1.01s, and `gather` with `time.sleep` instead of `await asyncio.sleep` back to 5.00s. The third case is the one worth having seen — blocking inside a coroutine freezes the whole event loop, `gather` cannot help, and nothing warns you. |

| 2026-12-08 | 2 — data layer | Postgres in Docker instead of JSON files. Two reasons: reading a JSON file inside `async def` is blocking I/O, which is exactly the bug lesson 4 warned about, and a real driver makes the async work real. Twelve seeded orders, five awkward on purpose. Policies are PDFs read with pypdf and cached per region. Idempotency is a primary key on `refunds.order_id` rather than a check in Python, so a second refund cannot be written even if a tool asks twice. |

| 2026-12-09 | 3 — restructure | Moved to a `src/` layout. I had dropped the one `uv init` generates, on the grounds that an MCP server is a script launched by path. That was wrong on two counts: the official MCP generator produces `src/my_server/`, and uv changed its own default to `src` in 0.12.0. The flat layout also showed its cost immediately — every test script needed a `sys.path.insert` before it could import anything. After the move the same script runs from any directory. |
| 2026-12-09 | 3 — server skeleton | `MCPServer` rather than `FastMCP`: the SDK renamed it in 2.x. Decorators and the `lifespan` hook are unchanged, so only the import line differs from the course material. The database pool opens in `lifespan` and closes in a `finally`, so a crash cannot leak connections. |

| 2026-12-09 | 3 — T1 tools | Four tools. Input schemas come from the type hints; the `Context` parameter is stripped out automatically, so the model never sees it. The one thing that took rethinking was where rules live: I first put the already-refunded check inside the tool, then moved it into `assess_return` with the refund passed as an argument, so every reason a return can be refused sits in one pure function. `issue_refund` deliberately takes no amount - the model picks the order, never the number. Verified by calling it directly for all five refusal cases without checking eligibility first; none paid out. |

| 2026-12-09 | 4 — T2 client | The client launches the server itself as a subprocess and talks over its stdin and stdout - no port, no URL, which is how Claude Desktop runs it too. `async with Client(...)` starts the process, opens the pipes, sends `initialize` and tears it all down on exit; v2 folds the transport, session and handshake the course writes out by hand into one object. No model is involved, because the pass test is a scripted run. One surprise: a tool result arrives twice, as `structured_content` and as a text block, and printing the text without parsing it gives escaped JSON rather than data. |

## Reflection

*Three paragraphs — what worked, what failed, and a BJIT adoption idea. Written once
the build is finished, so it describes what actually happened rather than what I
expected.*
