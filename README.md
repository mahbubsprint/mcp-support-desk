# mcp-support-desk

An MCP server for a retail support desk. A support agent pastes a customer message
into Claude; Claude looks up the order, checks it against the returns policy for that
region, and either issues a refund or escalates the ticket.

Built for the BJIT Academy *Introduction to Model Context Protocol* assignment.

## Status

| Task | What | Done |
|---|---|---|
| T1 | Four tools that read and write a Postgres database, tested in the Inspector | ✅ |
| T2 | A scripted client that lists and calls every tool | ✅ |
| T3 | A direct resource, a resource template and a prompt | ✅ |
| T4 | Connected to Claude, demoed live, every call logged | ✅ |
| Measurement | Tool selection 23/23 over 23 messages, three runs in a row | ✅ |

How it fits together, and why each part is a tool, resource or prompt:
[docs/architecture.md](docs/architecture.md).

## What it offers

| | Name | Who starts it |
|---|---|---|
| Tools | `lookup_order`, `check_return_eligibility`, `issue_refund`, `escalate_ticket` | the model decides |
| Resource | `policy://returns` | the app fetches |
| Resource template | `policy://{region}` | the app fetches, by the order's region |
| Prompt | `handle_ticket` | the user picks it |

The split is the point. Fetching a policy needs no judgement, so it is a resource.
Making it a tool would add a choice that can go wrong for no benefit. Issuing a refund
does need judgement, so it is a tool. Working a ticket is something a person starts,
so it is a prompt.

## Requirements

- [uv](https://docs.astral.sh/uv/), which manages Python 3.12
- Docker, for the Postgres container
- Claude Code, signed in, for the live demo and the tool-selection measurement

## Setup

```powershell
uv sync
copy .env.example .env
docker compose up -d
```

The database seeds itself the first time the volume is created. Postgres is
published on **5433**, not 5432, so it does not collide with an existing install.

## Run

```powershell
uv run mcp dev src/support_desk/server.py    # the Inspector, in a browser
uv run support-desk-client                   # a scripted run, no model involved
```

The client launches the server itself as a subprocess over stdio, lists the tools
and calls each one. There is no LLM in it: it walks a refundable ticket and one that
has to be escalated, asks for an order that does not exist, then reads both resources
and runs the prompt.

## Two ways to run the server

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

## Connecting it to Claude

Register the server once, for every Claude Code session and the Claude app:

```powershell
claude mcp add support-desk -s user -- "C:\path\to\mcp-support-desk\.venv\Scripts\python.exe" -m support_desk
claude mcp list    # should show support-desk as Connected
```

The command is the virtual environment's interpreter rather than `uv run`, because
Claude launches the server with its own environment and `uv` may not be on its PATH.

Postgres must be running before Claude starts the server.

`docs/claude_desktop_config.json` holds the same entry for a standalone Claude
Desktop install that reads that file. The Microsoft Store build of the Claude app
does not; it uses the registration above.

## Measuring tool selection

```powershell
uv run python eval/run_eval.py
```

The eval sends 23 hand-written customer messages to Claude, with the server's live
tool descriptions, and scores which tool it picks. Each question is one
`claude -p` call on the Claude Code subscription, with tools switched off and
structured output forced to one of the four tool names. No API key and no extra
service to start.

| Run | Score | What changed |
|---|---|---|
| 1 | 35% | Baseline. Almost every answer was `lookup_order` |
| 2 | 70% | Fixed the question the eval asked |
| 3 | 87% | Fixed the answer key |
| 4 | 91% | Nothing changed in the eval. Only the way it reaches Claude changed, to `claude -p` directly. One case flipped, which is noise, not an improvement |
| 5 | 100% | Two tool descriptions made explicit, one label fixed, the two ambiguous cases accept either answer. Three runs in a row |

Why each change was made is written up at the top of `eval/run_eval.py`.

## Reset the data

```powershell
docker compose exec db psql -U supportdesk -d supportdesk -c "delete from refunds where order_id <> '4455'; delete from escalations;"
```

To start completely fresh:

```powershell
docker compose down -v
docker compose up -d
```

## Tools

| Tool | Arguments | Reads | Writes |
|---|---|---|---|
| `lookup_order` | `order_id` | ✅ | |
| `check_return_eligibility` | `order_id` | ✅ | |
| `issue_refund` | `order_id`, `reason` | ✅ | ✅ |
| `escalate_ticket` | `order_id`, `reason` | ✅ | ✅ |

Three decisions worth knowing before reading the code:

**`issue_refund` has no `amount` parameter.** The figure comes from the order row.
The model can say which order and why, never how much, so a misread price cannot
become an overpayment.

**It re-checks the policy itself** rather than trusting that
`check_return_eligibility` was called first. Correctness does not depend on the
model following instructions.

**The database stops a double refund.** `order_id` is the primary key of the
refunds table. Two requests arriving at the same moment can both pass a check in
code, but only one row can ever be written.

## Data

Twelve orders, five of them awkward on purpose: one outside the return window, one
already refunded, one with no region recorded, one cancelled before dispatch, one
still in transit. A dataset where everything is refundable would let the model refund
everything and still look correct.

Returns policies are PDFs under `data/policies/`, one per region, with genuinely
different windows:

| Region | Standard return | Faulty item |
|---|---|---|
| UK | 30 days | 6 months |
| EU | 30 days, on top of the 14 day legal right of withdrawal | 2 years |
| US | 45 days | 90 days |

Records live in Postgres, documents stay on disk.

## Layout

```
src/support_desk/      the package
    server.py          MCP server: tools, resources, prompt
    store.py           orders, refunds, escalations in Postgres
    eligibility.py     the return decision, a plain function
    policies.py        reads the policy PDFs
    calllog.py         one log line per tool call
    client.py          the scripted client (T2)
eval/                  tool-selection measurement
data/policies/         the policy PDFs
db/init/               schema and seed, run by Postgres on first start
scripts/               regenerates the policy PDFs
docs/                  architecture, Claude config
```

`src/` rather than a flat layout, which is what the official MCP generator produces
and what `uv init` now defaults to. It forces the package to be installed before it
runs, so imports resolve the same way everywhere instead of depending on the working
directory.

`store.py` is the only module that queries Postgres. `policies.py` is the only one
that reads a file. The tools in `server.py` see neither.

## Secrets

None committed. There is no API key anywhere in this project. The live demo uses
the signed-in Claude app, and the eval calls `claude -p` on the same subscription.
`.env` is gitignored, and `.env.example`
shows every setting with safe local defaults.
