# 📇 Contact Book Management System

**SaiKet Systems – Software Development Internship · Task 5**

A modern, SaaS-style contact manager built with **Python** and **Streamlit**. Store, organise, search,
update, delete and export your contacts from a clean dashboard. Data is saved in a local JSON file, so it
survives restarts.

---

## Project Overview

The Contact Book Management System replaces a paper address book with an interactive web application.
It has a dashboard with live statistics, a validated contact form, card and table views, search and
filtering, safe editing and deletion, and one-click CSV export.

## Project Purpose

Give people a fast, friendly way to manage personal and professional contact details without
spreadsheets or manual notebooks, while demonstrating clean, modular Python code, input validation,
persistent storage and professional UI design.

## Features

| Area | What it does |
|------|--------------|
| **Dashboard** | Gradient statistic cards (total contacts, unique companies, recently added, with phone, with email), recent contacts list and a category breakdown |
| **Add Contact** | Full name, phone, email, company, job title, address, category and notes with required-field, email, phone and **duplicate** validation |
| **View Contacts** | Card or table view, sorting (name, newest, company, category), category filter and an empty state |
| **Search Contacts** | Search by name, phone, email or company, plus category filtering. Phone search ignores spaces and dashes |
| **Edit Contact** | Pick a contact, edit pre-filled details and save permanently |
| **Delete Contact** | Two-step confirmation before anything is removed |
| **Export Contacts** | UTF-8 CSV download (Excel-friendly), with optional category selection and preview |
| **Data management** | `contacts.json` is created automatically, written atomically, uses unique IDs and recovers safely from corrupted files |
| **About Project** | Introduction, purpose, features, technology stack, objectives and developer information |

## Technology Stack

- **Python 3.9+**: core programming
- **Streamlit**: web application and frontend
- **HTML / CSS**: custom styling in `style.css`
- **JSON**: persistent storage (`contacts.json`)
- **Pandas**: data handling and CSV export
- **Regular expressions**: email and phone validation

## Folder Structure

```
Task-5-Contact-Book/
├── app.py                  # Streamlit user interface and navigation
├── style.css               # Custom SaaS-style theme
├── contacts.json           # Data file (sample contacts included)
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/
│   └── config.toml         # Light theme + colours
├── utils/
│   ├── __init__.py
│   ├── contact_manager.py  # Storage, CRUD, search, statistics, export
│   └── validators.py       # Regex validation helpers
├── assets/
│   └── logo.png
├── screenshots/
│   └── README.txt
└── tests/                  # Automated tests (optional to run)
    ├── test_contact_manager.py
    └── test_app_flow.py
```

## Installation Instructions

1. Install **Python 3.9 or newer** from <https://www.python.org/downloads/> (tick *Add Python to PATH*).
2. Unzip the project and open the `Task-5-Contact-Book` folder in a terminal (or in VS Code).
3. *(Recommended)* Create a virtual environment:

   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```

4. Install the dependencies:

   ```cmd
   pip install -r requirements.txt
   ```

## How to Run

```cmd
streamlit run app.py
```

The app opens at <http://localhost:8501>. Press `Ctrl + C` in the terminal to stop it.

### Run the tests (optional)

```cmd
python -m unittest discover -s tests -v
```

The tests use a temporary data file, so your real `contacts.json` is never changed.

### Start with an empty contact book

Replace the contents of `contacts.json` with `[]`, or delete the file. It is recreated automatically.

### Deploy on Streamlit Community Cloud

Push the folder to GitHub, create a new app at <https://share.streamlit.io>, choose the repository and set
the main file to `app.py`. Note: Streamlit Cloud storage is temporary, so contacts saved online are reset when
the app restarts. Run locally for permanent storage.

## Screenshots

Add your screenshots to the `screenshots/` folder and they will show here.

| Dashboard | Add Contact |
|-----------|-------------|
| ![Dashboard](screenshots/dashboard.png) | ![Add Contact](screenshots/add-contact.png) |

| View Contacts | Search Contacts |
|---------------|-----------------|
| ![View](screenshots/view-contacts.png) | ![Search](screenshots/search-contacts.png) |

## Validation Rules

- **Full name:** required, 2–80 characters, at least one letter.
- **Phone / email:** at least one is required. Phone numbers need 7–15 digits (`+`, spaces, dashes and brackets allowed).
- **Duplicates:** a contact is rejected when its phone number (last 10 digits) or email already exists.

## Future Enhancements

- Import contacts from CSV or vCard
- Profile photos and favourite contacts
- Birthday reminders
- Bulk delete and merge duplicates
- Database backend (SQLite) and user login
- Dark mode toggle

## Author Information

- **Name:** *Your Name*   ← edit `DEVELOPER_NAME` in `app.py` and this line
- **Role:** Software Development Intern, SaiKet Systems
- **Email:** your.email@example.com
- **GitHub:** github.com/your-username
- **Project:** Contact Book Management System · Task 5
