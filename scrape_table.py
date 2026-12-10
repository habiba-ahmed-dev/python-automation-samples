#!/usr/bin/env python3
"""Scrape one HTML table from a public page and save it as CSV.

Checks robots.txt first, sends a normal user agent, and only reads pages that
are open to everyone. Standard library only, no installs needed.

Examples:
    python3 scrape_table.py --url "https://www.scrapethissite.com/pages/simple/" --out countries.csv
    python3 scrape_table.py --url URL --table 1 --out second_table.csv
"""

import argparse
import csv
import sys
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser

USER_AGENT = "TableToCsv/1.0 (small personal script; one page, one request)"


def http_get(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(request, timeout=timeout)


def robots_allows(url):
    """Return (allowed, reason). Reads robots.txt ourselves so we can send a user agent."""
    parts = urllib.parse.urlsplit(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    parser = urllib.robotparser.RobotFileParser()
    try:
        with http_get(robots_url, timeout=20) as response:
            text = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        if exc.code in (404, 410):
            return True, "no robots.txt (404), treated as allowed"
        return False, f"robots.txt answered HTTP {exc.code}, so automated access is refused"
    except urllib.error.URLError as exc:
        return True, f"robots.txt unreachable ({exc.reason}), continuing with one careful request"
    parser.parse(text.splitlines())
    if parser.can_fetch(USER_AGENT, url):
        return True, "allowed by robots.txt"
    return False, "robots.txt does not allow this path"


class TableCollector(HTMLParser):
    """Collects the cells of every top level <table> on the page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.depth = 0
        self.current = []
        self.row = []
        self.in_cell = False
        self.cell = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.depth += 1
            if self.depth == 1:
                self.current = []
        elif self.depth == 1 and tag == "tr":
            self.row = []
        elif self.depth == 1 and tag in ("td", "th"):
            self.in_cell = True
            self.cell = []
        elif self.in_cell and tag == "br":
            self.cell.append(" ")

    def handle_endtag(self, tag):
        if tag == "table" and self.depth:
            self.depth -= 1
            if self.depth == 0:
                self.tables.append(self.current)
        elif self.depth == 1 and tag in ("td", "th") and self.in_cell:
            self.row.append(" ".join("".join(self.cell).split()))
            self.in_cell = False
        elif self.depth == 1 and tag == "tr" and self.row:
            self.current.append(self.row)
            self.row = []

    def handle_data(self, data):
        if self.in_cell:
            self.cell.append(data)


def main():
    ap = argparse.ArgumentParser(description="Save an HTML table from a public page to CSV.")
    ap.add_argument("--url", required=True, help="public page URL")
    ap.add_argument("--table", type=int, default=0, help="which table on the page, starting at 0")
    ap.add_argument("--out", default="table.csv", help="output CSV file")
    args = ap.parse_args()

    if not args.url.startswith(("http://", "https://")):
        sys.exit("error: --url must start with http:// or https://")

    allowed, reason = robots_allows(args.url)
    print(f"robots: {reason}")
    if not allowed:
        sys.exit("stopped: not allowed to read this page")

    try:
        with http_get(args.url) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            html = response.read().decode(charset, errors="replace")
    except urllib.error.HTTPError as exc:
        sys.exit(f"stopped: the page answered HTTP {exc.code}")
    except urllib.error.URLError as exc:
        sys.exit(f"stopped: could not reach the page ({exc.reason})")

    collector = TableCollector()
    collector.feed(html)
    tables = [t for t in collector.tables if t]
    if not tables:
        sys.exit("stopped: no table found on that page")
    if args.table >= len(tables):
        sys.exit(f"stopped: the page has {len(tables)} table(s), asked for number {args.table}")

    rows = tables[args.table]
    header = rows[0]
    width = len(header)
    body = []
    for row in rows[1:]:
        row = row[:width] + [""] * (width - len(row))
        if any(cell.strip() for cell in row):
            body.append(row)

    with open(args.out, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(body)

    print(f"saved {len(body)} rows and {width} columns to {args.out}")


if __name__ == "__main__":
    main()
