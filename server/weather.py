import re
from datetime import date, datetime, timedelta, timezone

import fallback
from geo import HttpError, get_json

DAILY = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,sunrise,sunset,uv_index_max,wind_speed_10m_max"
CURRENT = "temperature_2m,apparent_temperature,relative_humidity_2m,is_day,precipitation,weather_code,pressure_msl,wind_speed_10m,wind_direction_10m"
LIMITS = {"max_days": 31, "max_future_days": 15, "earliest": "1950-01-01"}


def get_weather(lat, lon):
    try:
        d = get_json(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "current": CURRENT, "daily": DAILY, "forecast_days": 5, "timezone": "auto"},
            timeout=12,
        )
    except HttpError:
        # Open-Meteo rate limits shared hosting IPs, so fall back to MET Norway.
        return fallback.weather(lat, lon)
    c, dd = d["current"], d["daily"]
    return {
        "timezone": d["timezone"],
        "current": {
            "time": c["time"],
            "temp": c["temperature_2m"],
            "feelsLike": c["apparent_temperature"],
            "humidity": c["relative_humidity_2m"],
            "isDay": c["is_day"] == 1,
            "precipitation": c["precipitation"],
            "code": c["weather_code"],
            "pressure": c["pressure_msl"],
            "windSpeed": c["wind_speed_10m"],
            "windDir": c["wind_direction_10m"],
            "uvToday": dd["uv_index_max"][0],
            "sunrise": dd["sunrise"][0],
            "sunset": dd["sunset"][0],
        },
        "daily": [
            {
                "date": day,
                "code": dd["weather_code"][i],
                "max": dd["temperature_2m_max"][i],
                "min": dd["temperature_2m_min"][i],
                "rainChance": dd["precipitation_probability_max"][i],
                "rainSum": dd["precipitation_sum"][i],
                "uv": dd["uv_index_max"][i],
                "wind": dd["wind_speed_10m_max"][i],
            }
            for i, day in enumerate(dd["time"])
        ],
    }


def utc_today():
    return datetime.now(timezone.utc).date()


def parse_day(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        raise HttpError(400, "Dates must be real calendar dates in YYYY-MM-DD form.")
    try:
        return date.fromisoformat(s)
    except ValueError:
        raise HttpError(400, "One of those dates does not exist on the calendar.")


def validate_range(start, end):
    s, e = parse_day(start), parse_day(end)
    if e < s:
        raise HttpError(400, "The end date is before the start date.")
    days = (e - s).days + 1
    if days > LIMITS["max_days"]:
        raise HttpError(400, f"Pick a range of {LIMITS['max_days']} days or fewer (you picked {days}).")
    if start < LIMITS["earliest"]:
        raise HttpError(400, f"Dates before {LIMITS['earliest']} are not available.")
    latest = utc_today() + timedelta(days=LIMITS["max_future_days"])
    if e > latest:
        raise HttpError(400, f"Forecasts only reach {LIMITS['max_future_days']} days ahead. Choose an end date on or before {latest}.")


def get_range_temps(lat, lon, start, end):
    """The forecast API only reaches back about 90 days, so older dates come from the archive API."""
    cut = str(utc_today() - timedelta(days=85))
    fields = "temperature_2m_max,temperature_2m_min,weather_code"
    out = {}

    def add(data):
        d = data["daily"]
        for i, day in enumerate(d["time"]):
            if d["temperature_2m_max"][i] is not None:
                out[day] = {"date": day, "max": d["temperature_2m_max"][i], "min": d["temperature_2m_min"][i], "code": d["weather_code"][i]}

    base = {"latitude": lat, "longitude": lon, "daily": fields, "timezone": "auto"}
    try:
        if start < cut:
            add(get_json("https://archive-api.open-meteo.com/v1/archive", params={**base, "start_date": start, "end_date": min(end, cut)}, timeout=12))
        if end >= cut:
            add(get_json("https://api.open-meteo.com/v1/forecast", params={**base, "start_date": max(start, cut), "end_date": end}, timeout=12))
    except HttpError as err:
        # Backup source only covers the next week or so, so older ranges still report the error.
        out = {d["date"]: d for d in fallback.range_temps(lat, lon, start, end)}
        if not out:
            raise err

    days = [out[k] for k in sorted(out)]
    if not days:
        raise HttpError(404, "No temperature data exists for that place and date range.")
    return days
