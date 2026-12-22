import logging
import os
from pathlib import Path

import requests
import uvicorn
from fastapi import Body, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import db
import exporters
from geo import HttpError, resolve_location
from weather import get_range_temps, get_weather, validate_range

app = FastAPI(title="Skyward weather API", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.exception_handler(HttpError)
def http_error(_req: Request, err: HttpError):
    return JSONResponse({"error": err.message}, status_code=err.status)


@app.exception_handler(RequestValidationError)
def bad_request(_req: Request, _err: RequestValidationError):
    return JSONResponse({"error": "That request could not be read. Check the values and try again."}, status_code=400)


@app.exception_handler(Exception)
def server_error(_req: Request, err: Exception):
    logging.exception("unhandled error", exc_info=err)
    return JSONResponse({"error": "Something went wrong on the server."}, status_code=500)


@app.get("/api/location")
def location(q: str = ""):
    return resolve_location(q)


@app.get("/api/weather")
def weather(lat: float | None = None, lon: float | None = None):
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
        raise HttpError(400, "Latitude and longitude are required and must be valid numbers.")
    return get_weather(lat, lon)


@app.get("/api/search")
def search(q: str = ""):
    place = resolve_location(q)
    return {"place": place, "weather": get_weather(place["lat"], place["lon"])}


@app.get("/api/about")
def about(q: str = ""):
    q = q.strip()[:100]
    if not q:
        raise HttpError(400, "A place name is required.")
    params = {
        "action": "query", "format": "json", "generator": "search", "gsrlimit": 1, "gsrsearch": q,
        "prop": "extracts|pageimages|info", "exintro": 1, "explaintext": 1, "exsentences": 4,
        "piprop": "thumbnail", "pithumbsize": 480, "inprop": "url",
    }
    try:
        res = requests.get("https://en.wikipedia.org/w/api.php", params=params, headers={"User-Agent": "weather-app-assessment/1.0"}, timeout=10)
        res.raise_for_status()
    except requests.RequestException:
        raise HttpError(502, "Wikipedia could not be reached right now.")
    pages = list(res.json().get("query", {}).get("pages", {}).values())
    if not pages or not pages[0].get("extract"):
        return {"found": False}
    page = pages[0]
    return {
        "found": True,
        "title": page["title"],
        "extract": page["extract"],
        "url": page.get("fullurl"),
        "image": page.get("thumbnail", {}).get("source"),
    }


def build(body):
    if not isinstance(body, dict):
        raise HttpError(400, "That request could not be read. Check the values and try again.")
    location_text = str(body.get("location") or "").strip()
    if not location_text:
        raise HttpError(400, "Enter a location.")
    start, end = body.get("start_date"), body.get("end_date")
    validate_range(start, end)
    place = resolve_location(location_text)
    return {
        "query": location_text,
        "name": place["name"],
        "region": place["region"],
        "country": place["country"],
        "lat": place["lat"],
        "lon": place["lon"],
        "start_date": start,
        "end_date": end,
        "temps": get_range_temps(place["lat"], place["lon"], start, end),
        "note": str(body.get("note") or "").strip()[:300],
    }


def record_id(raw):
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value < 1:
        raise HttpError(400, "Record id must be a positive whole number.")
    return value


@app.post("/api/records", status_code=201)
def create_record(body=Body(default=None)):
    return db.create_record(build(body))


@app.get("/api/records")
def list_records():
    return db.all_records()


@app.get("/api/records/export")
def export_records(format: str = "json"):
    fmt = format.lower()
    if fmt not in exporters.FORMATS:
        raise HttpError(400, f'Unknown format "{fmt}". Use json, csv, xml, md or pdf.')
    media_type, ext = exporters.FORMATS[fmt]
    rows = db.all_records()
    content = {
        "json": exporters.to_json, "csv": exporters.to_csv, "xml": exporters.to_xml,
        "md": exporters.to_markdown, "pdf": exporters.to_pdf,
    }[fmt](rows)
    return Response(
        content,
        media_type=f"{media_type}; charset=utf-8" if fmt != "pdf" else media_type,
        headers={"Content-Disposition": f'attachment; filename="weather-records.{ext}"'},
    )


@app.get("/api/records/{rid}")
def get_record(rid: str):
    record = db.get_record(record_id(rid))
    if not record:
        raise HttpError(404, "That record does not exist. It may have been deleted.")
    return record


@app.put("/api/records/{rid}")
def update_record(rid: str, body=Body(default=None)):
    rid_int = record_id(rid)
    old = db.get_record(rid_int)
    if not old:
        raise HttpError(404, "That record does not exist. It may have been deleted.")
    body = body if isinstance(body, dict) else {}
    merged = {
        "location": body.get("location", old["query"]),
        "start_date": body.get("start_date", old["start_date"]),
        "end_date": body.get("end_date", old["end_date"]),
        "note": body.get("note", old["note"]),
    }
    return db.update_record(rid_int, build(merged))


@app.delete("/api/records/{rid}", status_code=204)
def delete_record(rid: str):
    if not db.delete_record(record_id(rid)):
        raise HttpError(404, "That record does not exist. It may already be deleted.")
    return Response(status_code=204)


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "DELETE"], include_in_schema=False)
def unknown_route(path: str):
    raise HttpError(404, "Unknown API route.")


dist = Path(__file__).resolve().parent.parent / "client" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="client")


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 4000)), reload=bool(os.environ.get("RELOAD")))
