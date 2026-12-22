import csv
import io
import json
import re
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

FORMATS = {
    "json": ("application/json", "json"),
    "csv": ("text/csv", "csv"),
    "xml": ("application/xml", "xml"),
    "md": ("text/markdown", "md"),
    "pdf": ("application/pdf", "pdf"),
}


def place(r):
    return ", ".join(p for p in (r["name"], r["region"], r["country"]) if p)


def to_json(rows):
    return json.dumps(rows, indent=2, ensure_ascii=False)


def to_csv(rows):
    def cell(v):
        s = "" if v is None else str(v)
        return "'" + s if re.match(r"^[=+\-@]", s) else s  # keep Excel from running cell text as a formula

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["record_id", "place", "latitude", "longitude", "date", "max_c", "min_c", "note"])
    for r in rows:
        for t in r["temps"]:
            writer.writerow([cell(v) for v in (r["id"], place(r), r["lat"], r["lon"], t["date"], t["max"], t["min"], r["note"])])
    return out.getvalue().rstrip("\n")


def to_xml(rows):
    records = []
    for r in rows:
        days = "\n".join(f'      <day date="{t["date"]}" maxC="{t["max"]}" minC="{t["min"]}"/>' for t in r["temps"])
        records.append(
            f'  <record id="{r["id"]}">\n'
            f"    <place>{escape(place(r))}</place>\n"
            f'    <latitude>{r["lat"]}</latitude>\n'
            f'    <longitude>{r["lon"]}</longitude>\n'
            f'    <startDate>{r["start_date"]}</startDate>\n'
            f'    <endDate>{r["end_date"]}</endDate>\n'
            f'    <note>{escape(r["note"])}</note>\n'
            f"    <days>\n{days}\n    </days>\n"
            "  </record>"
        )
    return '<?xml version="1.0" encoding="UTF-8"?>\n<records>\n' + "\n".join(records) + "\n</records>"


def to_markdown(rows):
    if not rows:
        return "# Saved weather searches\n\nNo records yet.\n"
    blocks = []
    for r in rows:
        block = f"## {place(r)} ({r['start_date']} to {r['end_date']})\n\n"
        if r["note"]:
            block += "> " + r["note"].replace("\n", " ") + "\n\n"
        block += "| Date | Max °C | Min °C |\n|---|---|---|\n"
        block += "\n".join(f"| {t['date']} | {t['max']} | {t['min']} |" for t in r["temps"]) + "\n"
        blocks.append(block)
    return "# Saved weather searches\n\n" + "\n".join(blocks)


def to_pdf(rows):
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    margin = 48
    y = height - margin

    def line(text, size=10, gap=14, grey=False):
        nonlocal y
        if y < margin:
            pdf.showPage()
            y = height - margin
        pdf.setFont("Helvetica", size)
        pdf.setFillGray(0.35 if grey else 0)
        pdf.drawString(margin, y, text)
        y -= gap

    line("Saved weather searches", 20, 30)
    if not rows:
        line("No records yet.", 11)
    for r in rows:
        y -= 8
        line(f"{place(r)}  ({r['start_date']} to {r['end_date']})", 14, 20)
        if r["note"]:
            line(r["note"], 10, 14, grey=True)
        for t in r["temps"]:
            line(f"{t['date']}    max {t['max']} °C    min {t['min']} °C")
    pdf.save()
    return buf.getvalue()
