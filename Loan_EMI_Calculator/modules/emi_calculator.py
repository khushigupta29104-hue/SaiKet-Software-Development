"""EMI calculation logic and input validation.

Formula
-------
    EMI = P * R * (1 + R)^N / ((1 + R)^N - 1)

    P = principal loan amount
    R = monthly interest rate  (annual rate % / 12 / 100)
    N = total number of monthly instalments

When the interest rate is 0 the formula is undefined (0 / 0), so the
EMI is simply ``P / N``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# ---- Supported input ranges -------------------------------------------------
MIN_LOAN_AMOUNT = 1_000.0            # Rs. 1,000
MAX_LOAN_AMOUNT = 100_000_000.0      # Rs. 10 crore
MIN_ANNUAL_RATE = 0.0                # %
MAX_ANNUAL_RATE = 50.0               # %
MIN_TENURE_MONTHS = 1
MAX_TENURE_MONTHS = 480              # 40 years


class ValidationError(ValueError):
    """Raised when loan inputs are missing, malformed or out of range."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass(frozen=True)
class EMIResult:
    """All headline figures for a loan."""

    principal: float
    annual_rate: float
    tenure_months: int
    monthly_emi: float
    total_payment: float
    total_interest: float

    @property
    def interest_share_percent(self) -> float:
        """Interest as a percentage of the total repayment."""
        return 100.0 * self.total_interest / self.total_payment


def _is_number(value) -> bool:
    """True for real, finite numbers (booleans are rejected)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def tenure_to_months(value, unit: str) -> int:
    """Convert a tenure given in 'Years' or 'Months' into whole months."""
    if not _is_number(value):
        raise ValidationError(["Loan tenure is missing or not a valid number."])
    unit = str(unit).strip().lower()
    if unit in ("years", "year"):
        months = value * 12
    elif unit in ("months", "month"):
        months = value
    else:
        raise ValidationError([f"Unknown tenure unit '{unit}'. Use Years or Months."])
    if abs(months - round(months)) > 1e-9:
        raise ValidationError(["Loan tenure must resolve to a whole number of months."])
    return int(round(months))


def validate_inputs(principal, annual_rate, tenure_months) -> list[str]:
    """Return a list of human-readable problems (empty list = inputs are valid)."""
    errors: list[str] = []

    if not _is_number(principal):
        errors.append("Enter a loan amount.")
    elif not MIN_LOAN_AMOUNT <= principal <= MAX_LOAN_AMOUNT:
        errors.append(
            f"Loan amount must be between {MIN_LOAN_AMOUNT:,.0f} and {MAX_LOAN_AMOUNT:,.0f} INR."
        )

    if not _is_number(annual_rate):
        errors.append("Enter an annual interest rate (use 0 for an interest-free loan).")
    elif not MIN_ANNUAL_RATE <= annual_rate <= MAX_ANNUAL_RATE:
        errors.append(
            f"Interest rate must be between {MIN_ANNUAL_RATE:g}% and {MAX_ANNUAL_RATE:g}%."
        )

    if not _is_number(tenure_months):
        errors.append("Enter a loan tenure.")
    elif tenure_months != int(tenure_months):
        errors.append("Loan tenure must be a whole number of months.")
    elif not MIN_TENURE_MONTHS <= tenure_months <= MAX_TENURE_MONTHS:
        errors.append(
            f"Loan tenure must be between {MIN_TENURE_MONTHS} month and "
            f"{MAX_TENURE_MONTHS // 12} years ({MAX_TENURE_MONTHS} months)."
        )
    return errors


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
    """Return the monthly EMI (unrounded) for the given loan terms."""
    errors = validate_inputs(principal, annual_rate, tenure_months)
    if errors:
        raise ValidationError(errors)

    months = int(tenure_months)
    if annual_rate == 0:
        return principal / months  # zero-interest special case

    r = annual_rate / 12 / 100
    # P*R*(1+R)^N / ((1+R)^N - 1)  ==  P*R / (1 - (1+R)^-N)
    # Written with log1p/expm1 so it stays accurate for very small rates.
    return principal * r / -math.expm1(-months * math.log1p(r))


def calculate_summary(principal: float, annual_rate: float, tenure_months: int) -> EMIResult:
    """Return EMI, total payment and total interest for a loan."""
    emi = calculate_emi(principal, annual_rate, tenure_months)
    total_payment = emi * int(tenure_months)
    return EMIResult(
        principal=float(principal),
        annual_rate=float(annual_rate),
        tenure_months=int(tenure_months),
        monthly_emi=emi,
        total_payment=total_payment,
        total_interest=total_payment - principal,
    )
