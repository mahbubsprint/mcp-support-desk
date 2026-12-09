"""Returns policies, read from the PDFs in data/policies/.

Policies are documents, not records, so they live on disk rather than in the
database. The text is extracted once per region and kept, since parsing a PDF on
every tool call would be wasted work for a file that changes twice a year.
"""

from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader

# The PDFs sit at the project root alongside db/ and scripts/, not inside the
# package: they are operational data a legal team edits, not code that ships.
# src/support_desk/policies.py -> up three -> the project root.
POLICY_DIR = Path(__file__).resolve().parents[2] / "data" / "policies"


class UnknownRegion(Exception):
    pass


def available_regions() -> list[str]:
    return sorted(p.stem.removeprefix("returns-") for p in POLICY_DIR.glob("returns-*.pdf"))


@lru_cache
def load_policy(region: str) -> str:
    """Return the policy text for a region, or raise UnknownRegion.

    Deliberately strict. An order with no region recorded should be escalated to a
    person, not quietly handed whichever policy happens to be the default - the
    windows differ by weeks and the wrong one costs a customer their refund.
    """
    path = POLICY_DIR / f"returns-{region.lower()}.pdf"
    if not path.exists():
        raise UnknownRegion(
            f"No returns policy for region {region!r}. Available: {', '.join(available_regions())}"
        )

    pages = (page.extract_text() or "" for page in PdfReader(path).pages)
    return "\n".join(pages).strip()
