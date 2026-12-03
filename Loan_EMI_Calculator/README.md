# Loan EMI Calculator

An interactive loan calculator built with Python and Streamlit. Enter a loan amount, an annual
interest rate and a tenure, and the app shows the monthly EMI, total interest, total repayment,
charts and a full month-by-month amortization schedule you can download as CSV.

> **SaiKet Systems – Software Development Internship, Task 1**

## Overview

Borrowers usually want to know one thing before taking a loan: *"What will I pay every month, and
how much will the loan really cost me?"* This project answers both questions with an accurate,
easy-to-use dashboard that runs fully offline.

## Objective

Develop an interactive application that calculates the Equated Monthly Installment (EMI) of a
loan from the principal amount, interest rate and loan tenure.

## Problem Statement

Calculating an EMI by hand is error-prone because it involves compound interest over many months.
The application automates the calculation, handles edge cases (such as a 0% interest rate),
validates inputs, and presents the result clearly with a breakdown of principal and interest.

## Features

- Interactive input form in the sidebar (loan amount, annual interest rate, tenure in years **or** months)
- Monthly EMI, total interest and total repayment (Indian ₹ digit grouping, e.g. ₹5,00,000)
- Zero-interest loans handled separately (`EMI = P / N`)
- Principal vs interest donut chart
- Remaining-balance and cumulative-interest line chart
- Yearly principal/interest breakdown chart and table
- Full monthly amortization schedule with opening balance, principal, interest and closing balance
- Download of the schedule as a CSV file
- Input validation with clear error messages (missing, non-numeric, out-of-range values)
- Reset button that restores the default values
- Responsive light-blue interface for desktop and mobile
- 28 automated unit tests

## Technologies Used

| Purpose            | Technology |
|--------------------|------------|
| Language           | Python 3.9+ |
| Web UI             | Streamlit  |
| Data handling      | Pandas     |
| Charts             | Plotly     |
| Testing            | unittest (also runs under pytest) |

No API keys or paid services are required.

## EMI Mathematical Formula

```
EMI = P × R × (1 + R)^N / ((1 + R)^N − 1)
```

| Symbol | Meaning |
|--------|---------|
| P | Principal loan amount |
| R | Monthly interest rate = Annual rate ÷ 12 ÷ 100 |
| N | Total number of monthly instalments |

If the annual interest rate is 0%, the formula divides zero by zero, so the app uses
`EMI = P / N`.

**Supported input ranges**

| Input | Minimum | Maximum |
|-------|---------|---------|
| Loan amount | ₹1,000 | ₹10,00,00,000 (10 crore) |
| Annual interest rate | 0% | 50% |
| Tenure | 1 month | 40 years (480 months) |

## Project Folder Structure

```
Loan_EMI_Calculator/
├── app.py                        # Streamlit dashboard (UI only)
├── requirements.txt
├── README.md
├── .gitignore
├── modules/
│   ├── __init__.py
│   ├── emi_calculator.py         # EMI formula + input validation
│   ├── repayment_schedule.py     # Amortization schedule, yearly summary, CSV export
│   ├── charts.py                 # Plotly figures
│   └── formatting.py             # Indian-rupee formatting helpers
├── tests/
│   ├── __init__.py
│   └── test_emi.py               # 28 unit tests
├── assets/
│   └── style.css                 # Dashboard theme
├── screenshots/
│   └── README.md                 # How to add real screenshots
└── docs/
    └── PROJECT_DOCUMENTATION.md
```

## Installation

1. Install Python 3.9 or newer and confirm with `python --version`.
2. Unzip the project and open a terminal inside the `Loan_EMI_Calculator` folder.

### Virtual environment setup

**Windows (PowerShell)**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

## How to Run the Application

```bash
streamlit run app.py
```

The app opens in your browser at <http://localhost:8501>.

## Testing Instructions

```bash
python -m unittest discover -s tests -v
# or
pytest
```

The tests cover the three sample cases, minimum and maximum loan amounts, zero interest,
invalid or missing inputs, schedule accuracy, final outstanding balance, CSV export and
number formatting.

## Expected Output

| Case | Loan amount | Rate | Tenure | Monthly EMI |
|------|-------------|------|--------|-------------|
| 1 | ₹5,00,000 | 8.5% | 5 years | ₹10,258.27 |
| 2 | ₹1,00,000 | 10% | 2 years | ₹4,614.49 |
| 3 | ₹2,00,000 | 0% | 2 years | ₹8,333.33 |

For case 1 the total repayment is ₹6,15,495.94 (total interest ₹1,15,495.94) and the final outstanding balance is ₹0.00.

## Author

**Ankita Gupta**
Software Development Intern – SaiKet Systems
pip install -r requirements.txt
streamlit run app.py
