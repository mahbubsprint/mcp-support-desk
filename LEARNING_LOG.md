# Learning log

One line per step, written as I go. Reflection at the bottom, written at the end.

| Date | Step | What happened |
|---|---|---|
| 2026-12-08 | 0a — bridge check | Probed the Claude Code CLI (2.1.304, native Windows install) with the exact flag set the bridge uses. All accepted, `structured_output` returns correctly. Then found the `claude_call.py` we were given is an older snapshot: it hardcodes `cwd="/tmp"`, which does not exist on Windows, so it fails before `claude` runs. The team fixed this upstream in November. Requested the current `tools/claude/` rather than forking it here. |
| 2026-12-08 | 0b — project skeleton | `uv init`, Python 3.12, `mcp` pinned to `>=2.3,<3`. Dropped the `src/` package layout for a flat one — an MCP server is a script Claude Desktop launches, and the extra indirection would not earn its place. `.gitignore` covers `.env` and `logs/` before the first commit. Wrote `docs/bridge.md`. |

## Reflection

*Three paragraphs — what worked, what failed, and a BJIT adoption idea. Written once
the build is finished, so it describes what actually happened rather than what I
expected.*
