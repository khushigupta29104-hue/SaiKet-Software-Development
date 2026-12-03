"""Month-by-month amortization schedule."""

from __future__ import annotations

import pandas as pd

from .emi_calculator import calculate_emi

SCHEDULE_COLUMNS = [
    "Month",
    "Year",
    "Opening Balance",
    "EMI",
    "Principal Paid",
    "Interest Paid",
    "Closing Balance",
    "Cumulative Interest",
]


def generate_schedule(principal: float, annual_rate: float, tenure_months: int) -> pd.DataFrame:
    """Build the full amortization schedule as a DataFrame (amounts in INR).

    Every month: interest = opening balance x monthly rate,
    principal paid = EMI - interest, closing = opening - principal paid.
    Calculations use full precision and are rounded to 2 decimals only
    for the returned values; the final closing balance is exactly 0.
    """
    emi = calculate_emi(principal, annual_rate, tenure_months)  # also validates
    months = int(tenure_months)
    monthly_rate = annual_rate / 12 / 100

    rows = []
    balance = float(principal)
    cumulative_interest = 0.0
    for month in range(1, months + 1):
        interest = balance * monthly_rate
        principal_paid = emi - interest
        closing = balance - principal_paid
        if month == months:
            closing = 0.0  # remove floating-point residue on the last instalment
        cumulative_interest += interest
        rows.append(
            (
                month,
                (month - 1) // 12 + 1,
                balance,
                emi,
                principal_paid,
                interest,
                max(closing, 0.0),
                cumulative_interest,
            )
        )
        balance = closing

    schedule = pd.DataFrame(rows, columns=SCHEDULE_COLUMNS)
    money_columns = SCHEDULE_COLUMNS[2:]
    schedule[money_columns] = schedule[money_columns].round(2)
    return schedule


def yearly_summary(schedule: pd.DataFrame) -> pd.DataFrame:
    """Aggregate the monthly schedule into one row per loan year."""
    yearly = (
        schedule.groupby("Year")
        .agg(
            **{
                "Total Paid": ("EMI", "sum"),
                "Principal Paid": ("Principal Paid", "sum"),
                "Interest Paid": ("Interest Paid", "sum"),
                "Closing Balance": ("Closing Balance", "last"),
            }
        )
        .round(2)
        .reset_index()
    )
    return yearly


def schedule_to_csv(schedule: pd.DataFrame) -> bytes:
    """Serialise the schedule to UTF-8 CSV bytes for download."""
    return schedule.to_csv(index=False).encode("utf-8")
