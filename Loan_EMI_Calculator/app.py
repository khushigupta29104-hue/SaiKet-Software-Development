"""Loan EMI Calculator - Streamlit dashboard (SaiKet Systems internship, Task 1)."""

from pathlib import Path

import streamlit as st

from modules import (
    ValidationError,
    calculate_summary,
    generate_schedule,
    schedule_to_csv,
    tenure_to_months,
    validate_inputs,
    yearly_summary,
)
from modules.charts import balance_line, principal_vs_interest_donut, yearly_breakdown_bar
from modules.emi_calculator import (
    MAX_ANNUAL_RATE,
    MAX_LOAN_AMOUNT,
    MAX_TENURE_MONTHS,
    MIN_LOAN_AMOUNT,
)
from modules.formatting import amount_in_words, format_inr, format_tenure

st.set_page_config(page_title="Loan EMI Calculator", page_icon="🏦", layout="wide")

# Default values (also used by the Reset button)
DEFAULTS = {
    "loan_amount": 500_000,
    "annual_rate": 8.5,
    "tenure_unit": "Years",
    "tenure_years": 5,
    "tenure_months": 60,
}


def load_css() -> None:
    css_path = Path(__file__).parent / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def init_state() -> None:
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)


def reset_inputs() -> None:
    """Button callback: restore every input to its default."""
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


def render_sidebar():
    """Draw the input form; return (principal, rate, tenure_months, errors)."""
    with st.sidebar:
        st.markdown(
            '<div class="sidebar-brand"><div class="logo">₹</div>'
            '<div><div class="name">EMI Calculator</div>'
            '<div class="sub">Plan your loan repayment</div></div></div>',
            unsafe_allow_html=True,
        )
        st.subheader("Loan details")

        principal = st.number_input(
            "Loan amount (₹)", min_value=int(MIN_LOAN_AMOUNT), max_value=int(MAX_LOAN_AMOUNT),
            value=None, step=10_000, key="loan_amount", placeholder="e.g. 500000",
            help=f"Between {format_inr(MIN_LOAN_AMOUNT)} and {format_inr(MAX_LOAN_AMOUNT)}.",
        )
        if principal is not None:
            st.markdown(
                f'<div class="input-hint">{format_inr(principal)} &nbsp;|&nbsp; {amount_in_words(principal)}</div>',
                unsafe_allow_html=True,
            )

        annual_rate = st.number_input(
            "Annual interest rate (%)", min_value=0.0, max_value=float(MAX_ANNUAL_RATE),
            value=None, step=0.1, format="%.2f", key="annual_rate", placeholder="e.g. 8.5",
            help="Enter 0 for an interest-free loan.",
        )

        unit = st.radio("Tenure unit", ["Years", "Months"], horizontal=True, key="tenure_unit")
        if unit == "Years":
            tenure_value = st.number_input(
                "Loan tenure (years)", min_value=1, max_value=MAX_TENURE_MONTHS // 12,
                value=None, step=1, key="tenure_years", placeholder="e.g. 5",
            )
        else:
            tenure_value = st.number_input(
                "Loan tenure (months)", min_value=1, max_value=MAX_TENURE_MONTHS,
                value=None, step=1, key="tenure_months", placeholder="e.g. 60",
            )

        st.button("↺  Reset to defaults", on_click=reset_inputs, width="stretch")
        st.caption("All calculations run locally. No data leaves your computer.")

    # Convert the tenure and validate everything before calculating
    try:
        tenure_months = tenure_to_months(tenure_value, unit)
    except ValidationError:
        tenure_months = None  # missing tenure is reported by validate_inputs below
    errors = validate_inputs(principal, annual_rate, tenure_months)
    return principal, annual_rate, tenure_months, errors


def render_header() -> None:
    st.markdown(
        '<div class="app-header"><h1>Loan EMI Calculator</h1>'
        "<p>See your monthly instalment, total interest and a full month-by-month repayment "
        "plan. Change any value in the sidebar and the results update instantly.</p></div>",
        unsafe_allow_html=True,
    )


def render_results(principal: float, annual_rate: float, tenure_months: int) -> None:
    result = calculate_summary(principal, annual_rate, tenure_months)
    schedule = generate_schedule(principal, annual_rate, tenure_months)
    yearly = yearly_summary(schedule)

    st.markdown(
        f'<div class="emi-card"><div class="label">Your monthly EMI</div>'
        f'<div class="value">{format_inr(result.monthly_emi, 2)}</div>'
        f'<div class="meta">{format_inr(principal)} at {annual_rate:g}% for '
        f"{format_tenure(tenure_months)} ({tenure_months} instalments)</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="stat-row">'
        f'<div class="stat-card"><div class="label">Principal amount</div>'
        f'<div class="value">{format_inr(result.principal)}</div></div>'
        f'<div class="stat-card"><div class="label">Total interest</div>'
        f'<div class="value">{format_inr(result.total_interest, 2)}</div></div>'
        f'<div class="stat-card accent"><div class="label">Total repayment</div>'
        f'<div class="value">{format_inr(result.total_payment, 2)}</div></div></div>',
        unsafe_allow_html=True,
    )

    overview_tab, schedule_tab, yearly_tab = st.tabs(["Overview", "Monthly schedule", "Yearly summary"])

    with overview_tab:
        left, right = st.columns([1, 1.25], gap="large")
        with left:
            st.markdown('<div class="panel-title">Principal vs interest</div>'
                        f'<div class="panel-sub">Interest is {result.interest_share_percent:.1f}% of everything you repay.</div>',
                        unsafe_allow_html=True)
            st.plotly_chart(principal_vs_interest_donut(result.principal, result.total_interest),
                            width="stretch", config={"displayModeBar": False})
        with right:
            st.markdown('<div class="panel-title">Remaining balance over time</div>'
                        '<div class="panel-sub">Outstanding principal after each monthly payment.</div>',
                        unsafe_allow_html=True)
            st.plotly_chart(balance_line(schedule), width="stretch",
                            config={"displayModeBar": False})
        st.markdown('<div class="panel-title">Repayment breakdown by year</div>'
                    '<div class="panel-sub">Early years go mostly to interest; later years mostly to principal.</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(yearly_breakdown_bar(yearly), width="stretch",
                        config={"displayModeBar": False})

    money_format = {col: "₹{:,.2f}" for col in schedule.columns if col not in ("Month", "Year")}
    with schedule_tab:
        st.download_button(
            "⬇  Download schedule (CSV)", data=schedule_to_csv(schedule),
            file_name="loan_repayment_schedule.csv", mime="text/csv",
        )
        st.dataframe(schedule.style.format(money_format), width="stretch",
                     hide_index=True, height=440)
        st.caption(f"Final outstanding balance: {format_inr(schedule['Closing Balance'].iloc[-1], 2)}")

    with yearly_tab:
        yearly_money = {col: "₹{:,.2f}" for col in yearly.columns if col != "Year"}
        st.dataframe(yearly.style.format(yearly_money), width="stretch", hide_index=True)


def main() -> None:
    load_css()
    init_state()
    principal, annual_rate, tenure_months, errors = render_sidebar()
    render_header()

    if errors:
        for message in errors:
            st.error(message, icon="⚠️")
        st.markdown(
            '<div class="empty-state">Fill in all three loan details in the sidebar '
            "to see your EMI and repayment plan.</div>",
            unsafe_allow_html=True,
        )
        return

    render_results(principal, annual_rate, tenure_months)


main()
