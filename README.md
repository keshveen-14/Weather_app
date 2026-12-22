# Skyward Weather

A full-stack weather app by **Keshveen Kaur**, built for the PM Accelerator AI Engineer Intern technical assessment.
It covers **both** assessments: #1 (frontend weather app) and #2 (backend with CRUD, API integration and export).

**Stack:** React (Vite) frontend, Python (FastAPI) backend, SQLite database.
**Data:** [Open-Meteo](https://open-meteo.com) (weather, forecast, history, fallback geocoding), OpenStreetMap (landmark search, map) and Wikipedia (place summary).
All data is live; nothing is hard-coded. No API keys are needed.

## Run it

Requires Python 3.10 or newer and Node.js 18 or newer.

```bash
npm run install:all     # pip install -r requirements.txt, then npm install for the client
npm start               # builds the React client and serves everything on http://localhost:4000
```

Or step by step:

```bash
pip install -r requirements.txt
cd client && npm install && npm run build && cd ..
python server/main.py   # http://localhost:4000  (set PORT=5000 to change it)
```

Development with hot reload: run `RELOAD=1 python server/main.py` (API on 4000) and `npm run dev --prefix client` (web on 5173).
Interactive API docs are at `/api/docs` while the server runs.

Requirements files: `requirements.txt` (Python) and `client/package.json` (React).

## What it does

### Assessment #1: frontend
- **Search any kind of place:** city, town, postal/zip code, landmark ("Eiffel Tower"), or GPS coordinates ("48.85, 2.35").
  Bare postal codes work for US ZIP codes; for other countries add the country ("411001 India").
- **Use my location** button (browser geolocation) with clear messages if permission is denied.
- **Current weather:** temperature, feels like, condition, humidity, wind with direction, rain chance, UV index,
  sunrise and sunset, pressure, today's high and low, and the place's own local time.
- **5-day forecast** with icons, highs, lows and rain chance. °C / °F switch (remembered on the device).
- **Things a traveller might not think of:** a "what to pack for today" line (from temperature, rain chance, UV and wind),
  local time at the destination, and day or night at the place changes the sky.
- **Responsive:** one column on phones, grid on desktop; works from 375 px up; light and dark mode follow the system.
- **Error handling:** unknown place, empty search, bad coordinates, blocked location, server or weather service down.
  Each message says what happened and what to do, and the previous result stays on screen.

### Assessment #2: backend
- **Create:** location + date range, validated (real calendar dates, end after start, max 31 days, not beyond 15 days
  ahead, not before 1950). The location is resolved against a geocoder (fuzzy match), so a place that does not exist is
  rejected. Daily high/low temperatures and conditions for the range are fetched and stored.
  Past dates use the historical archive, future dates the forecast, mixed ranges are merged.
- **Read:** list all saved trips, or one by id. Each trip shows average high/low, warmest day, coldest night, a chart and a
  day-by-day table.
- **Update:** change location, dates or note; everything is re-validated and temperatures are re-fetched.
- **Delete:** with a confirm step.
- **Export:** JSON, CSV, XML, Markdown and PDF (all saved trips).
- **API integration:** OpenStreetMap map of the place, a Wikipedia summary of it, and live weather for any saved trip.

## REST API

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/search?q=` | Resolve a place (text or `lat,lon`) and return current weather + 5-day forecast |
| GET | `/api/location?q=` | Resolve a place only |
| GET | `/api/weather?lat=&lon=` | Weather by coordinates |
| GET | `/api/about?q=` | Wikipedia summary for a place |
| POST | `/api/records` | Create a trip `{location, start_date, end_date, note}` |
| GET | `/api/records` | List trips |
| GET | `/api/records/{id}` | One trip |
| PUT | `/api/records/{id}` | Update a trip (any of the fields above) |
| DELETE | `/api/records/{id}` | Delete a trip |
| GET | `/api/records/export?format=json\|csv\|xml\|md\|pdf` | Download all trips |

Errors return `{ "error": "message" }` with a fitting status (400 invalid input, 404 not found, 502 upstream failure).

## Project layout

```
server/      main.py (routes)  geo.py (place lookup)  weather.py (forecast + range data + validation)
             db.py (SQLite)    exporters.py (csv/xml/md/pdf)
requirements.txt  Python dependencies
client/src/  App.jsx (search, current weather, forecast)  Planner.jsx (CRUD + export)
             Extras.jsx (map, Wikipedia summary)  lib.js (weather codes, units, API client)  styles.css
```

The SQLite file is created automatically at `server/data/weather.db`.

## Notes
- Open-Meteo's free API is for non-commercial use and needs no key.
- Place search returns the single best match from OpenStreetMap (Open-Meteo for numeric postal codes and as a fallback),
  so an ambiguous name like "Springfield" resolves to the most prominent one. Add a state or country to be specific.
- Public OpenStreetMap search is rate limited (about 1 request per second), which is plenty for a personal app.
