"""Display helpers (Indian digit grouping)."""

from __future__ import annotations


def format_inr(amount: float, decimals: int = 0, symbol: str = "₹") -> str:
    """Format a number the Indian way, e.g. 1234567.5 -> ₹12,34,567.50 (decimals=2)."""
    sign = "-" if amount < 0 else ""
    whole, _, fraction = f"{abs(amount):.{decimals}f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    grouped = ",".join(groups + [tail]) if groups else tail
    return f"{sign}{symbol}{grouped}" + (f".{fraction}" if decimals else "")


def amount_in_words(amount: float) -> str:
    """Short helper text such as '5.00 Lakh' or '1.20 Crore'."""
    if amount >= 1e7:
        return f"{amount / 1e7:.2f} Crore"
    if amount >= 1e5:
        return f"{amount / 1e5:.2f} Lakh"
    if amount >= 1e3:
        return f"{amount / 1e3:.2f} Thousand"
    return f"{amount:.0f}"


def format_tenure(months: int) -> str:
    """Return e.g. '5 years', '1 year 6 months' or '8 months'."""
    years, rem = divmod(int(months), 12)
    parts = []
    if years:
        parts.append(f"{years} year{'s' if years != 1 else ''}")
    if rem:
        parts.append(f"{rem} month{'s' if rem != 1 else ''}")
    return " ".join(parts)
