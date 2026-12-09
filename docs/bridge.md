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

Working, 9 December 2026, against Claude Code CLI 2.1.304 installed with the native
Windows installer.

```
POST /generate -> 200
{"output": {"category": "Delivery"}, "model": "claude-haiku-5-5",
 "ms": 2071, "usage": {"input": 1364, "output": 132}}
```

### It did not work to begin with

The shared copy of `claude_call.py` was written for macOS. On Windows the server
started and `GET /health` returned `{"ok": true}`, but every `POST /generate`
failed immediately:

```
400 {"error": "NotADirectoryError: [WinError 267] The directory name is invalid"}
```

A health check alone would have reported the bridge as fine. Only a real call
finds this.

Three changes, all of them described in the team's own *Windows and Linux
Prompt-Size Fix* note of 20 November:

| Was | Now | Why |
|---|---|---|
| `cwd="/tmp"` | `/tmp` if it exists, else `tempfile.gettempdir()` | Windows has no `/tmp`, so the process could not start |
| `--system-prompt <text>` | `--system-prompt-file <path>` | Windows caps a command line near 32,000 characters |
| `"claude"` | `shutil.which("claude")` | resolves `claude.exe` rather than relying on how the shell searches |

Plus `encoding="utf-8"` on the subprocess, so non-English text is not mangled by
the Windows default encoding, and a guard that refuses a schema larger than the
command line can carry.

The fix note describes a different repository's `tools/claude/`, which already
has these. This copy is FIR's and had not been updated — probably because FIR is
developed on macOS, where the original code works.

**If you install the CLI yourself, use the native Windows installer.** The npm
package's `claude.cmd` runs through `cmd.exe`, which has its own 8,191-character
limit and can corrupt the quote marks in the JSON schema argument.

## Running it

```powershell
cd <wherever fir-claude-bridge is>
py -3 bridge.py
```

`py -3`, not `python`. On this machine a Windows App Execution Alias intercepts
`python` and opens the Microsoft Store instead of running anything.

It prints `Claude Code bridge on http://127.0.0.1:8791` and stays running. Check it
with a real call, not just `/health`.

## Safety

The bridge has no authentication. Anyone who can reach port 8791 can spend your
subscription, so it stays bound to `127.0.0.1`. Every call counts against one person's
plan limits, exactly as if they had typed it into Claude Code themselves.
