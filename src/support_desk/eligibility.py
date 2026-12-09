"""Whether an order can be returned.

The decision is a plain function over a plain dict: no database, no MCP, no clock
it does not control. That makes it the one piece of this project that can be
checked exhaustively without starting anything.

The windows live here rather than being read out of the policy PDFs. Parsing
"within 30 days of delivery" out of prose to do date arithmetic is the kind of
step that fails quietly and pays the wrong customer. The PDFs stay the document a
person reads; these are the numbers the code applies.

They can drift apart, and that is a real cost. A production system would keep one
source and generate the document from it.
"""

from datetime import date

RETURN_WINDOWS = {
    # days from dispatch, for an ordinary return and for a faulty item
    "uk": {"standard": 30, "faulty": 183},
    "eu": {"standard": 30, "faulty": 730},
    "us": {"standard": 45, "faulty": 90},
}


def assess_return(
    order: dict, refund: dict | None = None, today: date | None = None
) -> dict:
    """Decide whether an order can be returned, and say why.

    Everything the decision depends on is an argument: the order, any refund it
    already has, and the date. Nothing is fetched and nothing is read from the
    clock, so every case can be reproduced exactly.

    `refund` is passed in rather than looked up because a prior refund is one of
    the reasons an order cannot be returned, and all of those reasons belong
    together.
    """
    today = today or date.today()
    verdict = {
        "order_id": order["id"],
        "eligible": False,
        "needs_human": False,
        "reason": "",
        "days_since_shipped": None,
        "window_days": None,
        "refundable_amount": None,
    }

    if refund is not None:
        verdict["reason"] = (
            f"Already refunded on {refund['refunded_at'][:10]} "
            f"({refund['amount']} {order['currency']}): {refund['reason']}"
        )
        return verdict

    if order["status"] == "cancelled":
        verdict["reason"] = "The order was cancelled before dispatch, so no payment was taken."
        return verdict

    if order["shipped_at"] is None or order["status"] == "shipped":
        verdict["reason"] = "The order has not been delivered yet. It cannot be returned until it arrives."
        return verdict

    region = order["region"]
    if region not in RETURN_WINDOWS:
        # Fail closed. The windows differ by weeks between regions, so guessing
        # one either refuses a valid return or pays one that is out of time.
        verdict["needs_human"] = True
        verdict["reason"] = (
            f"No returns policy applies: the order has region {region!r}. "
            f"A person needs to confirm which policy covers it."
        )
        return verdict

    window = RETURN_WINDOWS[region]["faulty" if order["faulty"] else "standard"]
    days = (today - date.fromisoformat(order["shipped_at"])).days

    verdict["days_since_shipped"] = days
    verdict["window_days"] = window
    verdict["eligible"] = days <= window

    if verdict["eligible"]:
        verdict["refundable_amount"] = order["amount"]
        kind = "faulty item" if order["faulty"] else "standard"
        verdict["reason"] = (
            f"Shipped {days} days ago, within the {window} day {kind} window for "
            f"{region.upper()}."
        )
    else:
        verdict["reason"] = (
            f"Shipped {days} days ago, outside the {window} day window for "
            f"{region.upper()}."
        )

    return verdict
