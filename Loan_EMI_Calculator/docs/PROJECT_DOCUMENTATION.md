# Project Documentation – Loan EMI Calculator

**Author:** Ankita Gupta
**Organization:** SaiKet Systems – Software Development Internship (Task 1)

## 1. Purpose

The application calculates the Equated Monthly Installment (EMI) for a loan and shows how every
rupee of repayment is split between principal and interest.

## 2. Workflow

1. The user enters loan amount, annual interest rate and tenure (years or months) in the sidebar.
2. `app.py` converts the tenure to months (`tenure_to_months`) and validates all three inputs (`validate_inputs`).
3. If validation fails, clear error messages are shown and no calculation is attempted.
4. If valid, `calculate_summary` produces the EMI, total repayment and total interest.
5. `generate_schedule` builds the monthly amortization table; `yearly_summary` aggregates it by year.
6. `charts.py` builds three Plotly figures; the schedule can be downloaded as CSV.
7. The Reset button restores the default inputs through a Streamlit callback.

Streamlit reruns the script on every change, so results update instantly.

## 3. Calculation Logic

**EMI formula**

```
EMI = P × R × (1 + R)^N / ((1 + R)^N − 1),   R = annual_rate / 12 / 100
```

The code uses the algebraically identical form `P·R / (1 − (1+R)^−N)` evaluated with
`log1p` and `expm1`. This stays numerically accurate for very small rates; a test compares it
with the textbook formula across 100 combinations of inputs.

**Zero interest:** when the rate is 0, `EMI = P / N`.

**Totals:** `total payment = EMI × N`, `total interest = total payment − P`.

**Amortization (for each month):**

```
interest        = opening balance × R
principal paid  = EMI − interest
closing balance = opening balance − principal paid
```

Calculations run at full floating-point precision and values are rounded to 2 decimals only
for display and export. On the last instalment the closing balance is set to exactly 0 to remove
floating-point residue.

## 4. Modules

| File | Responsibility |
|------|----------------|
| `app.py` | Page layout, sidebar form, results, tabs, CSV download, reset |
| `modules/emi_calculator.py` | Limits, `validate_inputs`, `tenure_to_months`, `calculate_emi`, `calculate_summary`, `ValidationError`, `EMIResult` |
| `modules/repayment_schedule.py` | `generate_schedule`, `yearly_summary`, `schedule_to_csv` |
| `modules/charts.py` | Donut, balance line and yearly stacked-bar charts |
| `modules/formatting.py` | `format_inr` (lakh/crore grouping), `amount_in_words`, `format_tenure` |
| `assets/style.css` | Theme, cards, responsive rules |
| `tests/test_emi.py` | Automated tests |

The calculation modules do not import Streamlit, so they can be tested and reused independently.

## 5. Input Validation

| Input | Rule |
|-------|------|
| Loan amount | Required, finite number, ₹1,000 – ₹10 crore |
| Annual interest rate | Required, finite number, 0% – 50% |
| Tenure | Required, whole number of months, 1 – 480 |

Booleans, NaN, infinity, text and empty values are rejected. Fields start with sensible defaults;
clearing a field produces a specific message such as "Enter a loan amount."

## 6. Testing Methodology

Automated tests (`python -m unittest discover -s tests -v`) include:

- **Sample cases:** ₹5,00,000 / 8.5% / 5 yrs (₹10,258.27), ₹1,00,000 / 10% / 2 yrs (₹4,614.49), ₹2,00,000 / 0% / 2 yrs (₹8,333.33).
- **Formula cross-check** against an independently written textbook formula over many inputs.
- **Boundaries:** minimum and maximum loan, 1-month and 40-year tenures, tiny interest rate.
- **Validation:** missing, out-of-range, non-numeric, NaN/inf, boolean and fractional-month inputs.
- **Schedule accuracy:** row count, first-month interest/principal split, balance continuity, principal sums to loan amount, interest sums to total interest, final balance exactly 0.
- **CSV export:** round trip through `pandas.read_csv`.
- **Formatting:** Indian digit grouping.

The Streamlit interface was additionally exercised with Streamlit's `AppTest` harness
(default view, all three sample cases, years/months switch, missing input, maximum loan, reset).

## 7. Limitations

- EMIs are computed on a fixed-rate, reducing-balance basis with monthly compounding. Real lenders may
  differ slightly because of processing fees, rounding conventions, day-count rules or floating rates.
- Prepayments and part-payments are not modelled.
