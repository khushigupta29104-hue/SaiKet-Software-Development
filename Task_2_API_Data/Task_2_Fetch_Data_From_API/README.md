# 🌤️ SkyCast: Live Weather Intelligence Dashboard

**Task 2: Fetch Data from API** | Software Development Internship, SaiKet Systems

SkyCast is an interactive weather dashboard built with Python and Streamlit. You type a city name, it calls the free **Open-Meteo** REST APIs, and it shows live conditions, a 5-day forecast and interactive Plotly charts in a glassmorphism interface. No API key is needed.

## Objectives
- Integrate a public REST API using Python `requests`
- Extract and process JSON data (current, hourly, daily)
- Present data dynamically (cards, forecast, charts)
- Handle errors gracefully (invalid city, timeout, no internet, missing fields)
- Combine a Python back end with a styled front end (HTML + CSS inside Streamlit)

## Features
| Area | What it does |
|------|--------------|
| City search | Validated input; empty/invalid names get helpful messages; "Other matches" picker for cities with the same name |
| Current weather | Temperature, feels-like, condition + icon, humidity, wind (with direction), pressure, visibility, cloud cover, day/night |
| Statistics cards | Max/min temperature, humidity, wind speed, UV index |
| 5-day forecast | Date, condition, icon, high/low, rain total |
| Charts (Plotly) | Temperature trend, humidity trend, wind speed, daily comparison (hover tooltips, legends, "now" marker) |
| Extras | °C/°F toggle, recent cities, auto-refresh (1/5/10/15 min), loading spinner, API status, last-updated time, live clock, day/night theme |
| Safety | If the API fails, **no weather is shown**; there is no dummy data anywhere in the app |

## Technology stack
Python 3.10+, Streamlit, Requests, Pandas, Plotly, HTML/CSS, Open-Meteo REST API.

## API information
| Purpose | Endpoint |
|---------|----------|
| City name → latitude/longitude | `https://geocoding-api.open-meteo.com/v1/search` |
| Coordinates → weather | `https://api.open-meteo.com/v1/forecast` |

Open-Meteo is free for non-commercial use, needs no key, and requires attribution (included in the app footer). Details are in `docs/PROJECT_DOCUMENTATION.md`.

## Installation (Windows, VS Code)
1. Install Python 3.10 or newer from python.org (tick **Add Python to PATH**).
2. In VS Code: **File → Open Folder…** and choose this project folder.
3. Open the terminal (**Terminal → New Terminal**) and run:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt and `.venv\Scripts\activate.bat`.

## Run
```powershell
streamlit run app.py
```
The browser opens at `http://localhost:8501`.

## Run the tests
```powershell
pip install -r requirements-dev.txt
pytest
```
The tests use simulated API responses, so they run offline.

## Project structure
```
Task_2_Fetch_Data_From_API/
├── app.py                    # Streamlit entry point
├── requirements.txt          # runtime dependencies
├── requirements-dev.txt      # + pytest
├── pytest.ini / conftest.py
├── .gitignore
├── .streamlit/config.toml    # dark theme, no telemetry
├── assets/style.css          # glassmorphism styling
├── modules/
│   ├── weather_api.py        # HTTP requests + error handling
│   ├── data_processing.py    # JSON → dict / DataFrame
│   ├── charts.py             # Plotly figures
│   ├── ui.py                 # HTML card builders
│   └── utils.py              # conversions, formatting, validation, weather codes
├── tests/                    # 59 unit and app tests
├── screenshots/README.md
└── docs/PROJECT_DOCUMENTATION.md
```

## Screenshots
Add your screenshots to `screenshots/` (see the list there), then they appear here:

![Dashboard](screenshots/01_dashboard.png)
![Charts](screenshots/02_forecast_charts.png)

## Deployment on Streamlit Community Cloud
1. Copy this folder into your cloned `SaiKet-Software-Development` repo as `Task_2_Fetch_Data_From_API` (next to your Task 1 folder; do not touch Task 1).
2. Commit and push:
```powershell
cd SaiKet-Software-Development
git add Task_2_Fetch_Data_From_API
git commit -m "Add Task 2: SkyCast weather dashboard"
git push
```
3. Go to https://share.streamlit.io, sign in with GitHub, click **Create app**.
4. Choose the repository `SaiKet-Software-Development`, the branch (usually `main`), and the main file path **`Task_2_Fetch_Data_From_API/app.py`**.
5. Click **Deploy**. No secrets are needed.

## Credits
Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).
py -m streamlit run app.py
