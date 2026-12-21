# Architecture: mcp-support-desk

An MCP server that lets Claude work a retail returns ticket. It looks up the order,
applies that region's returns policy, then refunds the order or hands it to a person.

## Flow

```mermaid
flowchart LR
    agent["Support agent"] -->|"1 pastes the customer email"| claude["Claude app<br/>decides which tool"]
    claude -->|"2 tool call, JSON-RPC over stdio"| server["support-desk<br/>MCP server"]
    server -->|"3 SQL"| db[("Postgres<br/>orders, refunds, escalations")]
    server -.->|reads| pdf["Policy PDFs<br/>uk, eu, us"]
    server -->|"4 result as JSON"| claude
    claude -->|"5 drafted reply"| agent
```

A typical refund goes round steps 2 to 4 three times: `lookup_order`, then
`check_return_eligibility`, then `issue_refund`. The server never calls a model.
Claude does the deciding. The server reads and writes data.

Over stdio, Claude starts the server as a subprocess, one per session. The same code
runs over streamable HTTP for a team, as one process shared by every client. The
`MCP_TRANSPORT` setting picks which.

## What the server offers, and why each is that kind of thing

| Kind | Name | Who decides | Why this kind |
|---|---|---|---|
| Tool | `lookup_order` | Model | Needs the order id from the message. Every later step depends on it |
| Tool | `check_return_eligibility` | Model | Date maths against the policy window, done in code. A model reading the policy prose could get a date wrong quietly and pay the wrong customer |
| Tool | `issue_refund` | Model | The only action that moves money. Takes an order and a reason, never an amount |
| Tool | `escalate_ticket` | Model | The safe exit for anything the other tools cannot judge |
| Resource | `policy://returns` | Application | Short, and the same for every ticket. There is nothing to choose, so it is not a tool |
| Resource template | `policy://{region}` | Application | Full policy text. The region comes from the order, so one template replaces three resources |
| Prompt | `handle_ticket` | User | A person starts the workflow. Written once, every ticket is worked the same way |

## Design decisions

- **No amount on the refund tool.** The figure comes from the order row, so a
  misread £19.99 cannot become 1999.
- **The refund tool checks the policy again.** Correctness does not depend on the
  model calling the eligibility check first.
- **The database blocks double refunds.** `order_id` is the primary key of
  `refunds`. Two requests arriving together can both pass a check in code, but only
  one row can be written.
- **Unknown means escalate.** An order with no region returns `needs_human`
  instead of a guessed policy.
- **Errors the model can act on.** An unknown order id comes back as a readable
  tool error, not a stack trace.
- **Every call logged, nothing the customer wrote.** `logs/calls.jsonl` records the
  tool, order id, duration and outcome. Refund reasons are left out.
- **Clear layers.** Only `store.py` talks to Postgres. Only `policies.py` reads a
  file. `eligibility.py` is a plain function with no I/O, so every case is testable.

## Measured: tool selection

`eval/run_eval.py` sends 23 hand-written customer messages to Claude, with the
server's live tool descriptions, and checks which tool it picks. Each question is a
single `claude -p` call on the Claude Code subscription, with tools off and the answer
forced to one of the four tool names. There is no API key anywhere in the project.

| Run | Score | What changed |
|---|---|---|
| 1 | 35% | Baseline. Almost every answer was `lookup_order`, which its own description says to call first |
| 2 | 70% | Fixed the question: which tool comes next, once the order is already looked up |
| 3 | 87% | Fixed the answer key: a plain refund request should go to the eligibility check first |
| 4 | 91% | Same eval, rerun. One case flipped: run-to-run noise, not an improvement |
| 5 | 100% | `escalate_ticket` and `issue_refund` descriptions say when to skip the check; one label fixed. Three runs in a row |

Two of the three jumps came from fixing the measurement, not the tools.
