# mcp-support-desk

An MCP server for a retail support desk. A support agent pastes a customer message
into Claude Desktop; Claude looks up the order, checks it against the returns policy
for that region, and either issues a refund or escalates the ticket.

Built for the BJIT Academy *Introduction to Model Context Protocol* assignment.

## Status

Tools, client, resources and a prompt (T1–T3). Claude Desktop and the
tool-selection measurement still to come.

## What it offers

| | Name | Who starts it |
|---|---|---|
| Tools | `lookup_order`, `check_return_eligibility`, `issue_refund`, `escalate_ticket` | the model decides |
| Resource | `policy://returns` | the app fetches |
| Resource template | `policy://{region}` | the app fetches, by the order's region |
| Prompt | `handle_ticket` | the user picks it |

The split is the point. Fetching a policy needs no judgement, so it is a resource —
making it a tool would add a choice that can go wrong for no benefit. Issuing a
refund does need judgement, so it is a tool. Working a ticket is something a person
starts, so it is a prompt.

## Run

```powershell
docker compose up -d
uv run mcp dev src/support_desk/server.py    # the Inspector, in a browser
uv run support-desk-client                   # a scripted run, no model involved
```

The client launches the server itself as a subprocess over stdio, lists the tools
and calls each one. There is no LLM in it: it walks a refundable ticket and one
that has to be escalated, then asks for an order that does not exist.

## Two ways to run it

| | Command | Who uses it |
|---|---|---|
| stdio | `uv run support-desk` | A local client launches it as a subprocess. Development. |
| HTTP | `MCP_TRANSPORT=streamable-http uv run support-desk` | Runs on its own at `http://127.0.0.1:8765/mcp`. How a team would use it. |

Same tools, same code. Only how the server is reached changes.

The difference shows up in the database. Over stdio each client starts its own
server process with its own connection pool, so ten agents means ten pools. Over
HTTP there is one server and one pool, shared by every client. Checked: three client
sessions against the HTTP server opened no new database connections.

Connect the client to a running HTTP server:

```powershell
$env:MCP_URL = "http://127.0.0.1:8765/mcp"
uv run support-desk-client
```

The default port is 8765, not the SDK's 8000. On Windows with Hyper-V or Docker,
ranges around 8000 are reserved and refuse to bind.

## Connecting it to Claude Desktop

Copy `docs/claude_desktop_config.json` to
`%APPDATA%\Claude\claude_desktop_config.json`, adjusting the path if the project
is somewhere else, then restart Claude Desktop. The tools appear under the
connectors icon.

The command is the virtual environment's interpreter rather than `uv run`, because
Claude Desktop launches the server with its own environment and `uv` may not be on
its PATH.

Postgres must be running before Claude Desktop starts the server.

## Reset the data

```powershell
docker compose exec db psql -U supportdesk -d supportdesk -c "delete from refunds where order_id <> '4455'; delete from escalations;"
```

## Tools

| Tool | Arguments | Reads | Writes |
|---|---|---|---|
| `lookup_order` | `order_id` | ✅ | |
| `check_return_eligibility` | `order_id` | ✅ | |
| `issue_refund` | `order_id`, `reason` | ✅ | ✅ |
| `escalate_ticket` | `order_id`, `reason` | ✅ | ✅ |

Two decisions worth knowing before reading the code:

**`issue_refund` has no `amount` parameter.** The figure comes from the order row.
The model can say which order and why, never how much, so a misread price cannot
become an overpayment.

**It re-checks the policy itself** rather than trusting that
`check_return_eligibility` was called first. Correctness does not depend on the
model following instructions.

## Requirements

- [uv](https://docs.astral.sh/uv/) — manages Python 3.12
- Docker, for the Postgres container
- Claude Desktop, for the live demo

## Run

```powershell
uv sync
copy .env.example .env
docker compose up -d
```

The database seeds itself the first time the volume is created. To start over:

```powershell
docker compose down -v
docker compose up -d
```

Postgres is published on **5433**, not 5432, so it does not collide with an
existing install.

## Data

Twelve orders, five of them awkward on purpose — one outside the return window, one
already refunded, one with no region recorded, one cancelled before dispatch, one
still in transit. A dataset where everything is refundable would let the model refund
everything and still look correct.

Returns policies are PDFs under `data/policies/`, one per region, with genuinely
different windows: 30 days in the UK, a 14 day withdrawal right in the EU, 45 days in
the US.

Records live in Postgres, documents stay on disk.

## Layout

```
src/support_desk/      the package
    server.py          MCP server, tools, resources, prompts
    store.py           orders, refunds, escalations
    policies.py        reads the policy PDFs
data/policies/         the PDFs themselves
db/init/               schema and seed, run by Postgres on first start
scripts/               regenerates the policy PDFs
docs/                  design notes
```

`src/` rather than a flat layout, which is what the official MCP generator produces
and what `uv init` now defaults to. It forces the package to be installed before it
runs, so imports resolve the same way everywhere instead of depending on the working
directory.

`store.py` is the only module that queries Postgres. `policies.py` is the only one
that reads a file. The tools in `server.py` see neither.

## Secrets

None. This project uses no API keys — see `docs/bridge.md`.
