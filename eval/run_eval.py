"""Score how often the right tool gets picked for a realistic customer message.

Reads the tool descriptions straight from the running server via the SDK's own
list_tools(), rather than a paraphrase kept separately - so a change to a
docstring is reflected here without anyone remembering to update two places.

    uv run python eval/run_eval.py

Needs Claude Code installed and signed in. It runs `claude -p` on the
subscription, so there is no API key and nothing else to start.

Measured, 2026-12-11, claude-haiku-5-5, 23 cases:

  v1  35%  "which ONE tool handles this?" - every case mentions an order
            number, and lookup_order's own docstring says "call this first
            whenever a customer mentions an order number". The model was
            answering a different, perfectly reasonable question than the
            one asked. Not a model failure - an eval design failure.

  v2  70%  reframed as "which tool is called NEXT, given lookup_order has
            already run" - fixed the above, surfaced a second one: every bare
            refund request was answered check_return_eligibility, which is
            actually correct per handle_ticket's own rule to never skip
            straight to a refund. The original golden labels were wrong, not
            the model.

  v3  87%  relabelled the bare-refund cases to check_return_eligibility, and
            added cases where eligibility is already stated as settled, where
            issue_refund is the correct next tool. Three cases still miss:
            two where a customer *claims* a colleague already approved it
            (the model checks anyway rather than trust an unverified claim -
            arguably the safer answer), and one policy dispute where it
            re-checks the policy instead of escalating the disagreement
            (a genuine, defensible edge case either way).

  rerun 91%  2026-12-18, same cases and prompt, now calling `claude -p`
            directly instead of through the bridge. Case 6 flipped to correct;
            7 and 17 still miss. One case in 23 is run-to-run noise, so this
            is not an improvement - it says the score is roughly 87-91%.

  v5  100%  three runs in a row, 2026-12-21. Four changes, each for a reason
            that holds outside this test:
            - case 7 relabelled: "you told me yesterday" is the customer's
              claim, not a check we recorded, so checking first is right
            - escalate_ticket now says: if the customer was told something
              different from the policy, escalate - honouring it is a
              person's call (fixed case 17)
            - issue_refund now says: once eligibility is confirmed, call it
              directly, since it re-checks anyway (fixed case 6, which was
              flipping between runs)
            - the two cases marked "ambiguous, both defensible" now accept
              either answer, instead of the file saying one thing and the
              scorer another
            The caveat: these are the same 23 cases the changes were made
            against. A fresh set of messages is the honest next test.

The lesson carried over directly from the RAG work: check the measuring tool
before trusting the number it gives you. Two of three score jumps here came
from fixing the eval's own question, not from touching a single tool or prompt.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cases import CASES  # noqa: E402
from claude_cli import ClaudeError, ask  # noqa: E402
from support_desk.server import mcp  # noqa: E402


async def tool_menu() -> tuple[str, list[str]]:
    """The real, current tool descriptions and their names, from the live server."""
    tools = await mcp.list_tools()
    names = [t.name for t in tools]
    block = "\n\n".join(f"### {t.name}\n{t.description}" for t in tools)
    return block, names


def classify(message: str, menu: str, names: list[str]) -> str:
    system = (
        "A support-desk system has ALREADY looked up the customer's order - "
        "lookup_order has run, and the order's details are known and valid. "
        "Given that, which ONE tool should be called NEXT to actually give the "
        "customer what they are asking for?\n\n"
        "If the message is a plain status or tracking question with nothing "
        "further to do, lookup_order is correctly both the first and only tool "
        "needed - answer lookup_order in that case.\n\n"
        "If the customer is asking for a refund but eligibility has not yet been "
        "confirmed in this conversation, the correct next tool is the eligibility "
        "check, not the refund itself - never skip straight to paying someone. "
        "Only answer with the refund tool if the message already states that "
        "eligibility was checked and approved.\n\n"
        f"{menu}"
    )
    schema = {
        "type": "object",
        "properties": {"tool": {"type": "string", "enum": names}},
        "required": ["tool"],
    }
    return ask(system=system, prompt=message, schema=schema)["tool"]


async def main() -> None:
    menu, names = await tool_menu()
    print(f"scoring against {len(names)} live tools: {', '.join(names)}\n")

    hits = 0
    for i, (message, expected) in enumerate(CASES, start=1):
        try:
            predicted = classify(message, menu, names)
        except ClaudeError as exc:
            print(f"Stopped: {exc}")
            return

        accepted = expected if isinstance(expected, tuple) else (expected,)
        ok = predicted in accepted
        hits += ok
        mark = "ok  " if ok else "WRONG"
        print(f"{i:>2}. {mark}  expected={' or '.join(accepted):<24} got={predicted:<24} {message[:55]}")

    print(f"\n{hits}/{len(CASES)} correct ({hits / len(CASES) * 100:.0f}%)")


if __name__ == "__main__":
    asyncio.run(main())
