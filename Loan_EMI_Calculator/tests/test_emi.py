"""Unit tests for the EMI calculator, schedule generator and helpers.

Run with:  python -m unittest discover -s tests -v    (or:  pytest)
"""

import io
import math
import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.emi_calculator import (  # noqa: E402
    MAX_LOAN_AMOUNT,
    MAX_TENURE_MONTHS,
    MIN_LOAN_AMOUNT,
    ValidationError,
    calculate_emi,
    calculate_summary,
    tenure_to_months,
    validate_inputs,
)
from modules.formatting import amount_in_words, format_inr, format_tenure  # noqa: E402
from modules.repayment_schedule import (  # noqa: E402
    generate_schedule,
    schedule_to_csv,
    yearly_summary,
)


def reference_emi(p, annual_rate, n):
    """Textbook formula, written independently of the module under test."""
    r = annual_rate / 12 / 100
    return p * r * (1 + r) ** n / ((1 + r) ** n - 1)


class TestEMIFormula(unittest.TestCase):
    def test_case_1_five_lakh_8_5_percent_5_years(self):
        emi = calculate_emi(500_000, 8.5, 60)
        self.assertAlmostEqual(emi, 10258.27, places=2)

    def test_case_2_one_lakh_10_percent_2_years(self):
        emi = calculate_emi(100_000, 10, 24)
        self.assertAlmostEqual(emi, reference_emi(100_000, 10, 24), places=6)
        self.assertAlmostEqual(emi, 4614.49, places=2)

    def test_case_3_zero_interest(self):
        emi = calculate_emi(200_000, 0, 24)
        self.assertEqual(emi, 200_000 / 24)
        summary = calculate_summary(200_000, 0, 24)
        self.assertAlmostEqual(summary.total_interest, 0.0, places=6)
        self.assertAlmostEqual(summary.total_payment, 200_000, places=6)

    def test_matches_reference_formula_across_inputs(self):
        for p in (1_000, 75_000, 2_500_000, MAX_LOAN_AMOUNT):
            for rate in (0.5, 6.9, 12, 36, 50):
                for n in (1, 12, 60, 240, MAX_TENURE_MONTHS):
                    with self.subTest(p=p, rate=rate, n=n):
                        self.assertAlmostEqual(
                            calculate_emi(p, rate, n) / reference_emi(p, rate, n), 1.0, places=9
                        )

    def test_minimum_loan_amount(self):
        emi = calculate_emi(MIN_LOAN_AMOUNT, 10, 12)
        self.assertAlmostEqual(emi, reference_emi(MIN_LOAN_AMOUNT, 10, 12), places=6)

    def test_maximum_loan_amount(self):
        emi = calculate_emi(MAX_LOAN_AMOUNT, 9, 240)
        self.assertAlmostEqual(emi, reference_emi(MAX_LOAN_AMOUNT, 9, 240), places=4)
        self.assertTrue(math.isfinite(emi))

    def test_single_month_loan_repays_principal_plus_one_month_interest(self):
        self.assertAlmostEqual(calculate_emi(12_000, 12, 1), 12_000 * 1.01, places=6)

    def test_tiny_interest_rate_stays_accurate(self):
        emi = calculate_emi(100_000, 0.0001, 12)
        self.assertAlmostEqual(emi, 100_000 / 12, delta=0.01)

    def test_summary_totals(self):
        s = calculate_summary(500_000, 8.5, 60)
        self.assertAlmostEqual(s.total_payment, s.monthly_emi * 60, places=6)
        self.assertAlmostEqual(s.total_interest, s.total_payment - 500_000, places=6)
        self.assertGreater(s.total_interest, 0)
        self.assertTrue(0 < s.interest_share_percent < 100)


class TestValidation(unittest.TestCase):
    def test_valid_inputs_have_no_errors(self):
        self.assertEqual(validate_inputs(500_000, 8.5, 60), [])

    def test_missing_inputs(self):
        self.assertEqual(len(validate_inputs(None, None, None)), 3)

    def test_out_of_range_inputs(self):
        self.assertTrue(validate_inputs(MIN_LOAN_AMOUNT - 1, 8, 12))
        self.assertTrue(validate_inputs(MAX_LOAN_AMOUNT + 1, 8, 12))
        self.assertTrue(validate_inputs(100_000, -0.1, 12))
        self.assertTrue(validate_inputs(100_000, 50.1, 12))
        self.assertTrue(validate_inputs(100_000, 8, 0))
        self.assertTrue(validate_inputs(100_000, 8, MAX_TENURE_MONTHS + 1))

    def test_non_numeric_nan_inf_and_bool_rejected(self):
        for bad in ("abc", float("nan"), float("inf"), True, [1]):
            with self.subTest(bad=bad):
                self.assertTrue(validate_inputs(bad, 8, 12))

    def test_fractional_months_rejected(self):
        self.assertTrue(validate_inputs(100_000, 8, 12.5))

    def test_calculate_emi_raises_validation_error(self):
        with self.assertRaises(ValidationError) as ctx:
            calculate_emi(None, 8, 12)
        self.assertTrue(ctx.exception.errors)

    def test_tenure_conversion(self):
        self.assertEqual(tenure_to_months(5, "Years"), 60)
        self.assertEqual(tenure_to_months(18, "Months"), 18)
        self.assertEqual(tenure_to_months(1.5, "years"), 18)
        for bad_args in ((None, "Years"), (2, "Weeks"), (0.3, "Years"), (float("nan"), "Months")):
            with self.subTest(args=bad_args), self.assertRaises(ValidationError):
                tenure_to_months(*bad_args)


class TestRepaymentSchedule(unittest.TestCase):
    CASES = [(500_000, 8.5, 60), (100_000, 10, 24), (200_000, 0, 24), (MAX_LOAN_AMOUNT, 12, 480), (1_000, 5, 1)]

    def test_row_count_and_final_balance_is_zero(self):
        for p, rate, n in self.CASES:
            with self.subTest(p=p, rate=rate, n=n):
                schedule = generate_schedule(p, rate, n)
                self.assertEqual(len(schedule), n)
                self.assertEqual(schedule["Closing Balance"].iloc[-1], 0.0)

    def test_first_month_split(self):
        schedule = generate_schedule(500_000, 8.5, 60)
        first = schedule.iloc[0]
        self.assertAlmostEqual(first["Interest Paid"], 500_000 * 0.085 / 12, places=2)
        self.assertAlmostEqual(first["Principal Paid"], 10258.27 - 3541.67, places=2)
        self.assertEqual(first["Opening Balance"], 500_000)

    def test_principal_paid_sums_to_loan_amount(self):
        for p, rate, n in self.CASES:
            with self.subTest(p=p, rate=rate, n=n):
                schedule = generate_schedule(p, rate, n)
                # rounding to paise may drift by at most half a paisa per row
                self.assertAlmostEqual(schedule["Principal Paid"].sum(), p, delta=0.005 * n + 0.01)

    def test_interest_sums_to_total_interest(self):
        for p, rate, n in self.CASES:
            with self.subTest(p=p, rate=rate, n=n):
                schedule = generate_schedule(p, rate, n)
                expected = calculate_summary(p, rate, n).total_interest
                self.assertAlmostEqual(schedule["Interest Paid"].sum(), expected, delta=0.005 * n + 0.01)
                self.assertAlmostEqual(schedule["Cumulative Interest"].iloc[-1], expected, delta=0.01)

    def test_balance_continuity_and_monotonic_decrease(self):
        schedule = generate_schedule(500_000, 8.5, 60)
        opening = schedule["Opening Balance"].iloc[1:].reset_index(drop=True)
        closing = schedule["Closing Balance"].iloc[:-1].reset_index(drop=True)
        pd.testing.assert_series_equal(opening, closing, check_names=False)
        self.assertTrue(schedule["Closing Balance"].is_monotonic_decreasing)
        self.assertTrue((schedule["Principal Paid"] > 0).all())

    def test_zero_interest_schedule(self):
        schedule = generate_schedule(200_000, 0, 24)
        self.assertTrue((schedule["Interest Paid"] == 0).all())
        self.assertTrue(((schedule["Principal Paid"] - 200_000 / 24).abs() < 0.01).all())

    def test_year_column(self):
        schedule = generate_schedule(100_000, 10, 30)
        self.assertEqual(schedule["Year"].tolist(), [1] * 12 + [2] * 12 + [3] * 6)

    def test_yearly_summary(self):
        schedule = generate_schedule(500_000, 8.5, 60)
        yearly = yearly_summary(schedule)
        self.assertEqual(yearly["Year"].tolist(), [1, 2, 3, 4, 5])
        self.assertAlmostEqual(yearly["Principal Paid"].sum(), schedule["Principal Paid"].sum(), places=1)
        self.assertEqual(yearly["Closing Balance"].iloc[-1], 0.0)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValidationError):
            generate_schedule(None, 8, 12)

    def test_csv_export_round_trip(self):
        schedule = generate_schedule(100_000, 10, 24)
        data = schedule_to_csv(schedule)
        self.assertIsInstance(data, bytes)
        reloaded = pd.read_csv(io.BytesIO(data))
        self.assertEqual(list(reloaded.columns), list(schedule.columns))
        self.assertEqual(len(reloaded), 24)
        self.assertEqual(reloaded["Closing Balance"].iloc[-1], 0.0)


class TestFormatting(unittest.TestCase):
    def test_indian_grouping(self):
        self.assertEqual(format_inr(0), "₹0")
        self.assertEqual(format_inr(999), "₹999")
        self.assertEqual(format_inr(1000), "₹1,000")
        self.assertEqual(format_inr(500000), "₹5,00,000")
        self.assertEqual(format_inr(12345678), "₹1,23,45,678")
        self.assertEqual(format_inr(10258.274, 2), "₹10,258.27")
        self.assertEqual(format_inr(-150000), "-₹1,50,000")

    def test_words_and_tenure(self):
        self.assertEqual(amount_in_words(500000), "5.00 Lakh")
        self.assertEqual(amount_in_words(25000000), "2.50 Crore")
        self.assertEqual(format_tenure(60), "5 years")
        self.assertEqual(format_tenure(18), "1 year 6 months")
        self.assertEqual(format_tenure(1), "1 month")


if __name__ == "__main__":
    unittest.main()
