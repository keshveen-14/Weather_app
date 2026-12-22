"""Backup weather source (MET Norway). Used when Open-Meteo refuses a shared hosting IP with a 429."""
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from tzfpy import get_tz

from geo import HttpError, get_json

UA = {"User-Agent": "weather-app-assessment/1.0 (learning project)"}
FORECAST = "https://api.met.no/weatherapi/locationforecast/2.0/complete"
SUN = "https://api.met.no/weatherapi/sunrise/3.0/sun"

# MET symbol -> WMO weather code, the scale the rest of the app already uses.
SYMBOLS = {
    "clearsky": 0, "fair": 1, "partlycloudy": 2, "cloudy": 3, "fog": 45,
    "lightrain": 61, "rain": 63, "heavyrain": 65,
    "lightrainshowers": 80, "rainshowers": 81, "heavyrainshowers": 82,
    "lightsleet": 67, "sleet": 67, "heavysleet": 67,
    "lightsleetshowers": 80, "sleetshowers": 81, "heavysleetshowers": 82,
    "lightsnow": 71, "snow": 73, "heavysnow": 75,
    "lightsnowshowers": 85, "snowshowers": 85, "heavysnowshowers": 86,
}


def to_wmo(symbol):
    name = (symbol or "clearsky").split("_")[0]
    if "thunder" in name:
        return 99 if "heavy" in name else 95
    return SYMBOLS.get(name, 3)


def _load(lat, lon):
    data = get_json(FORECAST, headers=UA, params={"lat": round(lat, 4), "lon": round(lon, 4)}, timeout=15)
    tz = ZoneInfo(get_tz(lon, lat) or "UTC")
    steps = []
    for item in data["properties"]["timeseries"]:
        local = datetime.fromisoformat(item["time"].replace("Z", "+00:00")).astimezone(tz)
        d = item["data"]
        inst = d["instant"]["details"]
        one, six = d.get("next_1_hours"), d.get("next_6_hours")
        rain = (one or six or {}).get("details", {}).get("precipitation_amount", 0) or 0
        symbol = ((one or six or d.get("next_12_hours") or {}).get("summary") or {}).get("symbol_code")
        steps.append({"local": local, "inst": inst, "rain": rain, "symbol": symbol, "six": (six or {}).get("details", {})})
    return str(tz), tz, steps


def _by_day(steps):
    days = defaultdict(list)
    for s in steps:
        days[s["local"].date().isoformat()].append(s)
    return days


def _daily(day, items):
    temps = [s["inst"]["air_temperature"] for s in items]
    temps += [s["six"]["air_temperature_max"] for s in items if "air_temperature_max" in s["six"]]
    temps += [s["six"]["air_temperature_min"] for s in items if "air_temperature_min" in s["six"]]
    noon = min(items, key=lambda s: abs(s["local"].hour - 12))
    wet = sum(1 for s in items if s["rain"] >= 0.1)
    return {
        "date": day,
        "code": to_wmo(noon["symbol"]),
        "max": round(max(temps), 1),
        "min": round(min(temps), 1),
        "rainChance": round(100 * wet / len(items)),
        "rainSum": round(sum(s["rain"] for s in items), 1),
        "uv": round(max(s["inst"].get("ultraviolet_index_clear_sky", 0) for s in items)),
        "wind": round(max(s["inst"]["wind_speed"] for s in items) * 3.6, 1),
    }


def _sun(lat, lon, day, tz):
    offset = datetime.now(tz).strftime("%z")
    offset = f"{offset[:3]}:{offset[3:]}"
    try:
        p = get_json(SUN, headers=UA, params={"lat": round(lat, 4), "lon": round(lon, 4), "date": day, "offset": offset})["properties"]
        return p["sunrise"]["time"][:16], p["sunset"]["time"][:16]
    except (HttpError, KeyError):
        return None, None


def weather(lat, lon):
    tz_name, tz, steps = _load(lat, lon)
    days = _by_day(steps)
    today = steps[0]["local"].date().isoformat()
    ordered = [d for d in sorted(days) if d >= today][:5]
    first = steps[0]
    sunrise, sunset = _sun(lat, lon, today, tz)
    is_day = bool(sunrise and sunset and sunrise <= first["local"].strftime("%Y-%m-%dT%H:%M") <= sunset)
    inst = first["inst"]
    daily = [_daily(d, days[d]) for d in ordered]
    return {
        "timezone": tz_name,
        "current": {
            "time": first["local"].strftime("%Y-%m-%dT%H:%M"),
            "temp": inst["air_temperature"],
            "feelsLike": inst.get("apparent_air_temperature", inst["air_temperature"]),
            "humidity": round(inst["relative_humidity"]),
            "isDay": is_day,
            "precipitation": first["rain"],
            "code": to_wmo(first["symbol"]),
            "pressure": inst["air_pressure_at_sea_level"],
            "windSpeed": round(inst["wind_speed"] * 3.6, 1),
            "windDir": inst["wind_from_direction"],
            "uvToday": daily[0]["uv"],
            "sunrise": sunrise,
            "sunset": sunset,
        },
        "daily": daily,
    }


def range_temps(lat, lon, start, end):
    _, _, steps = _load(lat, lon)
    out = []
    for day, items in sorted(_by_day(steps).items()):
        if start <= day <= end:
            d = _daily(day, items)
            out.append({"date": day, "max": d["max"], "min": d["min"], "code": d["code"]})
    return out
