# mcp-support-desk

An MCP server for a retail support desk. A support agent pastes a customer message
into Claude Desktop; Claude looks up the order, checks it against the returns policy
for that region, and either issues a refund or escalates the ticket.

Built for the BJIT Academy *Introduction to Model Context Protocol* assignment.

## Status

Early. Project skeleton only — tools, client, resources and prompts still to come.

## Requirements

- Python 3.12 (managed by `uv`)
- [uv](https://docs.astral.sh/uv/)
- Claude Desktop, for the live demo

## Run

```powershell
uv sync
```

Nothing to run yet.

## Layout

| Path | What it is |
|---|---|
| `docs/bridge.md` | The internal Claude Code bridge, and why an MCP client cannot use it |
| `LEARNING_LOG.md` | One line per build step |

## Secrets

None. This project uses no API keys — see `docs/bridge.md`.
