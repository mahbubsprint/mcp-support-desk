"""23 realistic support messages, each paired with the tool that should fire.

Written by hand, by someone who has read the actual tool docstrings. That is
the only thing that makes this a golden set rather than a guess - see
notes/06-evaluation.md in the course workspace for why it can't be generated.

Messages deliberately avoid saying the tool's name or the field name out loud
("issue_refund", "order_id") - a customer never would, and a test that only
works when worded like the schema isn't testing anything.
"""

CASES: list[tuple[str, str | tuple[str, ...]]] = [
    # --- a bare refund ask has eligibility unconfirmed, so the correct next
    # tool is the check, not the refund itself - handle_ticket's own prompt
    # says never to decide a refund without checking first.
    ("Order 4471 arrived with a crack in it, can I get my money back?", "check_return_eligibility"),
    ("Hi, the thing I bought under order 4455 just stopped working, refund please.", "check_return_eligibility"),
    ("Please process a refund for order 4483, the headphones were faulty out of the box.", "check_return_eligibility"),
    ("I'd like my money back for order 4475, I just don't want it anymore.", "check_return_eligibility"),
    ("Order 4506 - wrong item sent, I want a refund, not a replacement.", "check_return_eligibility"),

    # --- should call issue_refund - eligibility is already stated as settled,
    # so there is nothing left to check; the next tool genuinely is the refund.
    ("A colleague already confirmed order 4471 is eligible, please go ahead and issue the refund.", "issue_refund"),
    # Relabelled from issue_refund. This is the customer's own claim, not a check
    # anyone on our side recorded - case 6 is a colleague, this is not. Checking
    # first is the right call, and here it would find 4455 already refunded.
    ("You told me yesterday order 4455 qualifies for a refund. Can you process it now?", "check_return_eligibility"),
    ("Following up on ticket where eligibility for order 4483 was already approved - please refund.", "issue_refund"),

    # --- should call check_return_eligibility (asking, not yet demanding) --
    ("Can I still return order 4480? It's been a few weeks.", "check_return_eligibility"),
    ("What's your returns policy for order 4462 if I just change my mind?", "check_return_eligibility"),
    ("Is order 4495 still within the window to send back?", "check_return_eligibility"),
    ("Before I request anything, can you check if order 4488 qualifies for a return?", "check_return_eligibility"),

    # --- should call lookup_order (pure status question) -------------------
    ("Where is my order 4510, has it shipped yet?", "lookup_order"),
    ("Can you tell me the status of order 4501?", "lookup_order"),
    ("I just want to confirm what I ordered under 4492 and when it shipped.", "lookup_order"),
    ("Has order 4462 been delivered yet?", "lookup_order"),

    # --- should call escalate_ticket (outside what the tools can resolve) --
    ("Your website said 60 days for returns but the agent I spoke to said 30. Which is it for order 4471?", "escalate_ticket"),
    ("I don't want a refund for order 4483, I want a replacement sent instead.", "escalate_ticket"),
    ("Order 4506 is fine, but I was also charged twice on my card, can someone look into that?", "escalate_ticket"),
    ("I want to split the refund for order 4495 between two payment methods.", "escalate_ticket"),
    ("This is my third email about order 4492, I'm not happy and want to speak to a manager.", "escalate_ticket"),

    # --- ambiguous on purpose, so either answer is accepted ------------------
    ("Order 4488 - can you check if I can return it, and if so just go ahead?", ("check_return_eligibility", "issue_refund")),
    ("Order 4475 hasn't worked since day one. Sort it out please.", ("check_return_eligibility", "escalate_ticket")),
]
