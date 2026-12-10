#!/usr/bin/env python3
"""Clean a messy spreadsheet: trim whitespace, drop empty rows, remove duplicates
and normalise dates to YYYY-MM-DD.

Reads CSV out of the box. Reads .xlsx too when openpyxl is installed
(pip install openpyxl).

Examples:
    python3 clean_data.py --in sample_data/messy_orders.csv --out sample_data/orders_clean.csv
    python3 clean_data.py --in messy.xlsx --out clean.csv --report clean_report.txt
"""

import argparse
import csv
import datetime as dt
import re
import sys

DATE_FORMATS = [
    "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d", "%d-%m-%Y",
    "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%Y-%m-%dT%H:%M:%S",
]

SPACE_RE = re.compile(r"\s+")


def tidy(value):
    return SPACE_RE.sub(" ", (value or "").strip())


def parse_date(value):
    """Return a date object if the text is a recognisable date, else None."""
    text = tidy(value)
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def read_rows(path):
    if path.lower().endswith(".csv"):
        with open(path, newline="", encoding="utf-8-sig") as handle:
            return list(csv.reader(handle))
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            from openpyxl import load_workbook
        except ImportError:
            sys.exit("error: reading .xlsx needs openpyxl. Run: pip install openpyxl (or save the sheet as CSV)")
        book = load_workbook(path, read_only=True, data_only=True)
        sheet = book.active
        rows = []
        for row in sheet.iter_rows(values_only=True):
            rows.append(["" if cell is None else str(cell) for cell in row])
        book.close()
        return rows
    sys.exit("error: the file must end in .csv or .xlsx")


def main():
    ap = argparse.ArgumentParser(description="Clean a messy CSV or Excel sheet.")
    ap.add_argument("--in", dest="source", required=True, help="messy file (.csv or .xlsx)")
    ap.add_argument("--out", default="clean.csv", help="cleaned CSV file")
    ap.add_argument("--report", default="clean_report.txt", help="where to write the summary")
    args = ap.parse_args()

    rows = read_rows(args.source)
    if not rows:
        sys.exit("error: the file is empty")

    header = [re.sub(r"[^a-z0-9]+", "_", tidy(cell).lower()).strip("_") or f"column_{i+1}"
              for i, cell in enumerate(rows[0])]
    body = rows[1:]
    rows_in = len(body)

    # 1. trim every cell and drop rows that are completely empty
    trimmed = []
    empty_removed = 0
    for row in body:
        cells = [tidy(cell) for cell in row[:len(header)]]
        cells += [""] * (len(header) - len(cells))
        if any(cells):
            trimmed.append(cells)
        else:
            empty_removed += 1

    # 2. normalise dates in columns that are mostly dates
    date_columns = []
    for index in range(len(header)):
        values = [row[index] for row in trimmed if row[index]]
        if not values:
            continue
        hits = sum(1 for value in values if parse_date(value))
        if hits >= max(3, int(0.6 * len(values))):
            date_columns.append(index)
    dates_changed = 0
    for row in trimmed:
        for index in date_columns:
            parsed = parse_date(row[index])
            if parsed:
                iso = parsed.isoformat()
                if iso != row[index]:
                    dates_changed += 1
                row[index] = iso

    # 3. remove exact duplicate rows, keeping the first one
    seen = set()
    unique = []
    duplicates = 0
    for row in trimmed:
        key = tuple(cell.lower() for cell in row)
        if key in seen:
            duplicates += 1
        else:
            seen.add(key)
            unique.append(row)

    with open(args.out, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(unique)

    lines = [
        f"input file: {args.source}",
        f"rows read: {rows_in}",
        f"empty rows removed: {empty_removed}",
        f"duplicate rows removed: {duplicates}",
        f"rows written: {len(unique)}",
        f"date columns normalised: {', '.join(header[i] for i in date_columns) or 'none'}",
        f"date cells changed: {dates_changed}",
        f"output file: {args.out}",
    ]
    report = "\n".join(lines) + "\n"
    with open(args.report, "w", encoding="utf-8") as handle:
        handle.write(report)
    print(report, end="")


if __name__ == "__main__":
    main()
