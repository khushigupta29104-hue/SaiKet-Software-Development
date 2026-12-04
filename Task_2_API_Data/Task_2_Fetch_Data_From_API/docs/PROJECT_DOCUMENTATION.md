# SkyCast: Project Documentation

## 1. Overview
SkyCast fetches live weather from Open-Meteo and displays it in a Streamlit dashboard. The code is split into small modules so each file has one job and is easy to explain.

## 2. Architecture
```
Browser  ──►  app.py (Streamlit UI + session state + caching)
                │
                ├── modules/utils.py            validation, unit conversion, formatting, weather-code table
                ├── modules/weather_api.py      requests → Open-Meteo (geocoding + forecast), custom errors
                ├── modules/data_processing.py  JSON → dict / pandas DataFrames (defensive parsing)
                ├── modules/charts.py           Plotly figures
                └── modules/ui.py               HTML for cards (all API text escaped)
                assets/style.css                glassmorphism look, responsive rules
```

## 3. API workflow
1. User types a city → `utils.validate_city_name` checks it (empty, too short, digits/symbols).
2. `weather_api.search_city` calls the **Geocoding API** (`name`, `count`, `language`) and reads `results[]` → name, region, country, latitude, longitude. No results → `CityNotFoundError`. Input like `Paris, France` is split so the part after the comma is used to rank matches.
3. `weather_api.fetch_forecast` calls the **Forecast API** with the coordinates and:
   - `current`: temperature, apparent temperature, humidity, is_day, weather_code, cloud cover, pressure, wind speed/direction/gusts
   - `hourly`: temperature, humidity, wind speed, rain probability, visibility
   - `daily`: weather code, max/min temperature, UV index, rain sum, max wind, sunrise, sunset
   - `timezone=auto`, `forecast_days=5`
4. `data_processing` converts the JSON into a dict (`parse_current`) and DataFrames (`parse_daily`, `parse_hourly`).
5. `app.py` renders cards from those objects and passes DataFrames to `charts.py`.

Data is always requested in °C and km/h. The °C/°F toggle converts in Python, so switching units makes **no extra API call**.

## 4. Error handling
| Problem | Where handled | What the user sees |
|---------|---------------|--------------------|
| Empty / invalid text | `validate_city_name` | Yellow warning, no API call |
| City not found | `search_city` → `CityNotFoundError` | Red message suggesting spelling check |
| No internet | `APIConnectionError` | "Could not connect…" |
| Slow API | `APITimeoutError` (10 s timeout) | "Took too long…" |
| HTTP 4xx/5xx, 429 | `APIResponseError` | Message with status code / rate-limit hint |
| Invalid JSON / wrong shape | `_get_json`, `validate_forecast_response` | "Unexpected format" message |
| Missing optional field | `_to_float`, `_numbers` | Shown as **N/A**; chart shows "No data" placeholder |
| Missing essential field (current temperature, `daily`) | `APIResponseError` | Error message, nothing displayed |

When any error occurs the dashboard shows only the message, never invented values.

## 5. Performance
- `st.cache_data`: geocoding cached 1 hour; forecast cached 50 s per coordinate pair; API status 60 s.
- Unit toggle, chart redraws and sidebar actions reuse cached data.
- Auto-refresh uses `st.fragment(run_every=...)`, so only the dashboard area reruns.
- All requests use timeouts; only one forecast call per search.

## 6. UI notes
- Cards are HTML strings from `ui.py` styled by `assets/style.css` (glass blur, gradients, hover lift, responsive CSS grids).
- The page theme switches between a brighter day sky and a deep night sky using the API's `is_day` value.
- The header clock is a small JavaScript component, so it shows the visitor's own local time.
- Respects `prefers-reduced-motion`; buttons and inputs have visible focus outlines.

## 7. Testing
`pytest` runs 59 tests covering: unit conversion, validation, weather codes, API success/failure paths (timeout, connection error, HTTP errors, invalid JSON, empty results), parsing with missing fields, chart building, and full app runs using Streamlit's `AppTest` with a simulated network (default load, °F toggle, empty search, invalid city, API failure, missing data). Test data lives in `tests/sample_data.py` and is never used by the app.

## 8. Possible viva questions
- **Why two API calls?** The forecast API needs coordinates; the geocoding API converts names to coordinates.
- **Why cache?** Avoid repeated calls on every Streamlit rerun.
- **Why convert units in Python?** Fewer API calls and instant toggling.
- **How do you avoid showing wrong data?** Strict validation; errors stop rendering.
- **How is it deployed?** Push to GitHub, point Streamlit Community Cloud at `Task_2_Fetch_Data_From_API/app.py`.
