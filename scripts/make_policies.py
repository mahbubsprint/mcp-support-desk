"""Generate the returns policy PDFs in data/policies/.

Development only. The PDFs are committed, so this is here to show where they came
from and to regenerate them if the wording changes.

    uv run python scripts/make_policies.py
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).resolve().parents[1] / "data" / "policies"

POLICIES = {
    "uk": (
        "Returns Policy — United Kingdom",
        [
            ("Standard returns",
             "Items may be returned within 30 days of delivery for any reason, in their "
             "original packaging. Refunds are issued to the original payment method "
             "within 5 working days."),
            ("Faulty items",
             "An item that is faulty, damaged on arrival or not as described may be "
             "returned within 6 months of delivery, regardless of the 30 day window. "
             "Original packaging is not required."),
            ("Not returnable",
             "Orders cancelled before dispatch, since no payment was taken. Orders still "
             "in transit; the customer should wait for delivery or refuse it at the door. "
             "Perishable goods and personalised items, unless faulty."),
            ("Refund amount",
             "The full price paid for the item. Delivery charges are refunded only where "
             "the item was faulty."),
        ],
    ),
    "eu": (
        "Returns Policy — European Union",
        [
            ("Right of withdrawal",
             "Under EU consumer law the customer may withdraw from the purchase within 14 "
             "days of delivery without giving a reason. This right cannot be shortened."),
            ("Standard returns",
             "Beyond the withdrawal period, items may be returned within 30 days of "
             "delivery in their original packaging."),
            ("Faulty items",
             "A legal guarantee of conformity applies for 2 years from delivery. A faulty "
             "item may be repaired, replaced or refunded within that period."),
            ("Not returnable",
             "Orders cancelled before dispatch. Orders still in transit. Perishable goods "
             "and personalised items, unless faulty."),
            ("Refund amount",
             "The full price paid, including standard delivery, where the customer "
             "withdraws within 14 days."),
        ],
    ),
    "us": (
        "Returns Policy — United States",
        [
            ("Standard returns",
             "Items may be returned within 45 days of delivery for any reason. Items must "
             "be unused and in their original packaging."),
            ("Defective items",
             "A defective item may be returned within 90 days of delivery. The customer is "
             "not charged for return shipping."),
            ("Not returnable",
             "Orders cancelled before dispatch. Orders still in transit. Final sale items, "
             "gift cards and personalised items, unless defective."),
            ("Refund amount",
             "The purchase price of the item. Original shipping is refunded only for "
             "defective items. A restocking fee of 15 percent applies to opened items "
             "returned after 30 days."),
        ],
    ),
}


def build(region, title, sections):
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]

    for heading, body in sections:
        story.append(Paragraph(heading, styles["Heading2"]))
        story.append(Paragraph(body, styles["BodyText"]))
        story.append(Spacer(1, 8))

    path = OUT / f"returns-{region}.pdf"
    SimpleDocTemplate(str(path), pagesize=A4, title=title).build(story)
    return path


OUT.mkdir(parents=True, exist_ok=True)
for region, (title, sections) in POLICIES.items():
    print(f"wrote {build(region, title, sections)}")
