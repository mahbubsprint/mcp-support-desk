# The Claude Code bridge

Notes on the internal tool this project uses for its model calls, and on one thing it
deliberately does not do.

## What it is

An app can't log in to Claude. A person can.

The bridge is a small HTTP server that runs on your own machine and forwards requests
to the `claude` command, which is already signed in with your subscription. So an
application gets model answers without an API key and without a per-call bill.

```
app  ──HTTP──▶  bridge (127.0.0.1:8791)  ──▶  claude -p  ──▶  your subscription
```

Development and evaluation only. Production uses real providers.

## The two files

`bridge.py` is the HTTP server. `GET /health` says it's alive, `POST /generate` runs
one call.

`claude_call.py` does the work: builds the command line, runs `claude`, and turns the
reply into `{"output", "model", "ms", "usage"}`. It also strips `ANTHROPIC_API_KEY` and
similar variables from the child environment, so a key sitting in a shell or a `.env`
can never be billed by accident.

## Where this project uses it

One place: scoring tool selection in `eval/run_eval.py`.

That evaluation asks a single question — given these tool descriptions and this
customer message, which tool applies? — and expects a JSON answer matching a schema.
One prompt in, one structured object out. That is exactly the shape the bridge serves.

No API key is used anywhere in this repository.

## Where it can't be used, and why

The bridge cannot drive the MCP client in `client.py`, and it is worth being precise
about why, because the reason is not a limitation anyone chose.

Every call runs:

```
claude -p --tools "" --output-format json --json-schema {...}
```

`--tools ""` turns tools off, and `-p` is one shot with no conversation. An MCP client
needs the opposite:

1. send the tool list to the model
2. the model replies "call `lookup_order` with 4471"
3. the client runs the tool
4. the client sends the result **back** to the model
5. the model continues, or answers

Steps 2 to 5 are a multi-turn loop with tool support. The bridge has neither.

This is the same wall the team's own architecture diagram shows: the single-shot
agents honour the bridge switch, while the agentic path is marked "switch ignored,
API keys". Same cause.

It happens not to matter here. The pass test for T2 is *"scripted run lists and calls
each tool correctly"*, so the client calls the tools directly and no model is involved.
The live demo in T4 runs inside Claude Desktop, which is the subscription anyway.

## Status on this machine

Verified working, 8 December 2026, against Claude Code CLI 2.1.304:

| | |
|---|---|
| CLI | `claude.exe`, native Windows installer (not npm) |
| `--system-prompt-file` | accepted |
| `--json-schema`, `--tools ""`, `--effort` | accepted |
| `structured_output` in the reply | present and correct |

**Not yet running.** The copy of `claude_call.py` shared with us is an older snapshot
than the team's current one. It hardcodes `cwd="/tmp"`, a path that does not exist on
Windows, so the call fails before `claude` starts. It also passes the system prompt as
a command-line argument, which Windows caps near 32,000 characters.

Both were fixed upstream — the team's *Windows and Linux Prompt-Size Fix* note of
20 November describes the changes. The right move is to pull the current
`tools/claude/` from that repository rather than maintain a private patch here.

## If you install the CLI yourself

Use the **native Windows installer**. Avoid the npm package: its `claude.cmd` runs
through `cmd.exe`, which has its own 8,191-character limit and can corrupt the quote
marks in the JSON schema argument.

## Safety

The bridge has no authentication. Anyone who can reach port 8791 can spend your
subscription, so it stays bound to `127.0.0.1`. Every call counts against one person's
plan limits, exactly as if they had typed it into Claude Code themselves.
