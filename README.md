# mcp-support-desk

An MCP server for a retail support desk. A support agent pastes a customer message
into Claude Desktop; Claude looks up the order, checks it against the returns policy
for that region, and either issues a refund or escalates the ticket.

Built for the BJIT Academy *Introduction to Model Context Protocol* assignment.

## Status

Data layer done. Tools, client, resources and prompts still to come.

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
