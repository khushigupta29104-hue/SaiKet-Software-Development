# 🎯 Advanced Number Guessing Game

A full-featured, database-backed number guessing game built with **Python, Streamlit, SQLite, Pandas and Plotly**.
Developed for the **SaiKet Software Development Internship – Task 4**.

## Project overview

The computer picks a secret number and the player finds it using rule-based hints. The app goes well beyond a
basic guessing game: five game modes, four difficulty levels, a scoring engine, achievements, a SQLite leaderboard,
per-player history and an interactive analytics dashboard, all wrapped in a dark/light gaming UI.

## Objective

Design and build a complete, modular, tested Python web application that demonstrates clean architecture,
persistent storage, data analysis and a polished user interface, without using any paid API or API key.

## Features

| Area | What you get |
|---|---|
| **Game modes** | Classic, Timed (live countdown + speed bonus), Survival (fewer attempts, no hint tokens), Challenge (4 escalating rounds), Practice (unlimited, unscored) |
| **Difficulty** | Easy 1–50 / 10 attempts, Medium 1–100 / 7, Hard 1–500 / 10, Expert 1–1000 / 10. Difficulty changes scoring *and* which hints you see |
| **Smart hints** | Too high / too low, very close, getting warmer / colder, distance bands, even or odd, prime or composite, higher/lower half. Every hint is computed from the secret, so hints can never contradict each other and never reveal the number |
| **Scoring** | Base points × mode multiplier, attempts-left bonus, speed bonus, hint penalty, winning-streak bonus (+10% per win, max +50%), Challenge round bonus. Scores can never be negative |
| **Achievements** | First Win, Lucky Guess, Perfect Guess, Speed Master, Expert Player, Winning Streak, Challenge Champion, Dedicated Player, with progress bars |
| **Leaderboard** | Top 10 for total score, highest score, fastest wins, most wins and best streak |
| **Analytics** | Games played vs won, win/loss donut, score progression, performance by difficulty, average attempts, mode performance, insights, recent games |
| **History** | Every finished game saved in SQLite, with filters and CSV download |
| **Settings** | Dark/light theme, sound toggle, rename/switch player, clear history and reset statistics (both need confirmation), instructions |
| **UI** | Custom CSS, gradients, rounded cards, hover effects, sidebar navigation, heat meter, range tracker, progress bars, badges, responsive layout |

## Technologies used

Python 3.10+ · Streamlit · SQLite (`sqlite3`) · Pandas · Plotly · custom CSS · `random`, `time`, `wave` (generated sound effects)

## Project folder structure

```
Task_4_Number_Guessing_Game/
├── app.py                  # Streamlit entry point (routing, sidebar, theme)
├── database.py             # SQLite layer: schema, queries, transactions
├── game_logic.py           # Modes, difficulties, hint engine, Game state machine
├── scoring.py              # Scoring algorithm
├── achievements.py         # Achievement definitions and progress
├── analytics.py            # Pandas preparation + Plotly figures
├── sounds.py               # Synthesised sound effects
├── theme.py                # Dark / light colour tokens
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/config.toml  # Base theme and server settings
├── components/
│   ├── ui.py               # Shared HTML helpers, tables, username form
│   ├── dashboard.py        # Home page
│   ├── game.py             # Setup, live game and result screens
│   ├── leaderboard.py
│   ├── history.py
│   ├── analytics_page.py
│   ├── achievements_page.py
│   └── settings.py
├── assets/style.css        # Custom CSS
├── database/               # game_data.db is created here on first run
├── tests/                  # 33 unit and end-to-end tests
└── docs/screenshots/
```

## Installation

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt
```

## How to run locally

```bash
streamlit run app.py
```

Open http://localhost:8501, choose a username and press **Quick start**. The SQLite file
`database/game_data.db` and all tables are created automatically on first launch, and data
persists across restarts.

### Run in VS Code
1. **File → Open Folder…** and pick `Task_4_Number_Guessing_Game`.
2. Open the terminal (**Ctrl+`**), create the virtual environment and install the requirements (above).
3. Press **Ctrl+Shift+P → Python: Select Interpreter** and choose the `.venv` one.
4. Run `streamlit run app.py` in the terminal.

### Run the tests
```bash
python -m unittest discover -s tests -v
```

## How to deploy on Streamlit Community Cloud

1. Push the project to a **public GitHub repository** (steps below).
2. Go to <https://share.streamlit.io> and sign in with GitHub.
3. Click **Create app → Deploy a public app from GitHub**.
4. Choose your repository and branch, and set **Main file path** to `app.py`
   (if the project sits in a sub-folder of the repo, use `Task_4_Number_Guessing_Game/app.py`).
5. Press **Deploy**. Dependencies are installed from `requirements.txt` and the database is initialised on start.

### Push to GitHub
```bash
cd Task_4_Number_Guessing_Game
git init
git add .
git commit -m "Task 4: Advanced Number Guessing Game"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

### ⚠️ Data persistence on Streamlit Cloud

Streamlit Community Cloud uses an **ephemeral local filesystem**. The SQLite file is created and works while the
app runs, but **data may be lost when the app restarts, sleeps, or is redeployed**. Locally the database is
permanent. For guaranteed permanent cloud storage, replace the SQLite layer in `database.py` with a hosted
database (for example Supabase/PostgreSQL or Turso); all SQL is isolated in that one module.

## Scoring at a glance

`score = (base + attempts-left bonus + speed bonus − hint penalty) × mode multiplier + streak bonus + round bonus`

Base points: Easy 100 · Medium 200 · Hard 400 · Expert 700. Multipliers: Classic ×1, Timed ×1.25, Survival ×1.5,
Challenge ×1.25. A win always scores at least 10% of base; a loss scores 0 (Challenge keeps points from cleared rounds).

## Notes and design decisions

- **No passwords:** the app stores only a username. Anyone typing an existing name plays as that player, which is
  fine for a demo but not for secure competition.
- Practice games are saved to history but are excluded from streaks, the leaderboard and achievements.
- Time is stored in UTC and shown as "Played (UTC)".
- Navigating away mid-game keeps the game, but the clock keeps running.
- Sound effects are generated in Python; browsers may block autoplay until you have clicked on the page.

## Screenshots

| | |
|---|---|
| ![Home (dark)](docs/screenshots/01-home-dark.png) | ![Home (light)](docs/screenshots/02-home-light.png) |
| ![Game setup](docs/screenshots/03-game-setup.png) | ![Gameplay](docs/screenshots/04-gameplay.png) |
| ![Analytics](docs/screenshots/05-analytics.png) | ![Leaderboard](docs/screenshots/06-leaderboard.png) |
| ![Achievements](docs/screenshots/07-achievements.png) | ![Settings](docs/screenshots/08-settings.png) |

## Future enhancements

- Hosted database for permanent cloud persistence and real authentication
- Head-to-head multiplayer and daily challenges
- Custom number ranges and a "player thinks, computer guesses" mode
- Weekly/monthly leaderboards and shareable result cards
- Persisting theme and sound preferences per player
