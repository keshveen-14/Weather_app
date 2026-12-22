"""Place search. OpenStreetMap Nominatim first (it knows landmarks), Open-Meteo as the fallback."""
import re

import requests

UA = {"User-Agent": "weather-app-assessment/1.0 (learning project)"}
COORDS = re.compile(r"^\s*(-?\d{1,3}(?:\.\d+)?)\s*[,;\s]\s*(-?\d{1,3}(?:\.\d+)?)\s*$")


class HttpError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def get_json(url, headers=None, params=None, timeout=10):
    try:
        res = requests.get(url, headers=headers, params=params, timeout=timeout)
    except requests.RequestException:
        raise HttpError(502, "The weather service could not be reached. Check your connection and try again.")
    if not res.ok:
        raise HttpError(502, f"The weather service returned an error ({res.status_code}). Try again in a moment.")
    return res.json()


def shape(name, region, country, lat, lon):
    return {"name": name, "region": region or "", "country": country or "", "lat": lat, "lon": lon}


def reverse(lat, lon):
    try:
        data = get_json(
            "https://nominatim.openstreetmap.org/reverse",
            UA,
            {"format": "jsonv2", "zoom": 10, "lat": lat, "lon": lon},
        )
    except HttpError:
        data = {}
    a = data.get("address", {})
    name = a.get("city") or a.get("town") or a.get("village") or a.get("county") or data.get("name") or f"{lat:.2f}, {lon:.2f}"
    return shape(name, a.get("state"), a.get("country"), lat, lon)


def search_nominatim(q):
    found = get_json(
        "https://nominatim.openstreetmap.org/search",
        UA,
        {"format": "jsonv2", "addressdetails": 1, "limit": 1, "accept-language": "en", "q": q},
    )
    if not isinstance(found, list) or not found:
        return None
    hit = found[0]
    a = hit.get("address", {})
    town = a.get("city") or a.get("town") or a.get("village") or a.get("municipality") or ""
    name = hit.get("name") or town or q
    parts = [v for v in (town, a.get("state")) if v and v != name]
    region = ", ".join(dict.fromkeys(parts))
    return shape(name, region, a.get("country"), float(hit["lat"]), float(hit["lon"]))


def search_open_meteo(q):
    data = get_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": q, "count": 1, "language": "en", "format": "json"},
    )
    results = data.get("results") or []
    if not results:
        return None
    r = results[0]
    return shape(r["name"], r.get("admin1"), r.get("country"), r["latitude"], r["longitude"])


def resolve_location(query):
    q = str(query or "").strip()
    if not q:
        raise HttpError(400, "Enter a place to search: a city, postal code, landmark, or coordinates.")
    if len(q) > 120:
        raise HttpError(400, "That search is too long. Try a shorter place name.")

    m = COORDS.match(q)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
        if not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise HttpError(400, "Coordinates are out of range. Latitude is -90 to 90 and longitude is -180 to 180.")
        return reverse(lat, lon)

    # Bare numbers match many countries on OpenStreetMap, so Open-Meteo's ranking is better for those.
    numeric = re.fullmatch(r"\d{4,10}", q) is not None
    finders = [search_open_meteo, search_nominatim] if numeric else [search_nominatim, search_open_meteo]
    failure = None
    for find in finders:
        try:
            hit = find(q)
            if hit:
                return hit
        except HttpError as err:
            failure = err
    if failure:
        raise failure

    raise HttpError(404, f'No place found for "{q}". Check the spelling, or try a nearby city or a postal code.')
