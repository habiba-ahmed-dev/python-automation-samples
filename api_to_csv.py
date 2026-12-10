#!/usr/bin/env python3
"""Call a public API and save the answer as JSON and CSV.

Uses Open-Meteo (https://open-meteo.com), a free weather API that needs no key.
Standard library only.

Examples:
    python3 api_to_csv.py --out sample_data/weather.csv
    python3 api_to_csv.py --cities "Cairo:30.04,31.24" "Alexandria:31.20,29.92" --out weather.csv
"""

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.open-meteo.com/v1/forecast"
DEFAULT_CITIES = ["Cairo:30.04,31.24", "Alexandria:31.20,29.92", "Tanta:30.79,31.00"]


def call_api(lat, lon, attempts=3, timeout=20):
    params = urllib.parse.urlencode({
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "timezone": "auto",
    })
    url = f"{API}?{params}"
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "WeatherToCsv/1.0"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt < attempts:
                wait = 2 ** (attempt - 1)
                print(f"[retry {attempt}/{attempts - 1}] {exc}; waiting {wait}s", file=sys.stderr)
                time.sleep(wait)
    raise RuntimeError(f"API did not answer after {attempts} attempts: {last_error}")


def main():
    ap = argparse.ArgumentParser(description="Call a public API and save JSON plus CSV.")
    ap.add_argument("--cities", nargs="*", default=DEFAULT_CITIES,
                    help='entries like "Cairo:30.04,31.24"')
    ap.add_argument("--out", default="api_result.csv", help="output CSV file")
    ap.add_argument("--json-out", default="api_result.json", help="output JSON file")
    args = ap.parse_args()

    rows = []
    for entry in args.cities:
        try:
            name, coords = entry.split(":", 1)
            lat, lon = [part.strip() for part in coords.split(",", 1)]
            lat, lon = float(lat), float(lon)
        except ValueError:
            sys.exit(f'error: bad city entry "{entry}", use Name:latitude,longitude')

        try:
            data = call_api(lat, lon)
        except RuntimeError as exc:
            print(f"[skip] {name}: {exc}", file=sys.stderr)
            continue

        current = data.get("current", {})
        rows.append({
            "city": name,
            "latitude": data.get("latitude", lat),
            "longitude": data.get("longitude", lon),
            "time": current.get("time", ""),
            "temperature_c": current.get("temperature_2m", ""),
            "humidity_pct": current.get("relative_humidity_2m", ""),
            "wind_kmh": current.get("wind_speed_10m", ""),
        })
        print(f"got {name}: {rows[-1]['temperature_c']} C at {rows[-1]['time']}")

    if not rows:
        sys.exit("error: no data collected")

    with open(args.json_out, "w", encoding="utf-8") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
    with open(args.out, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"saved {len(rows)} rows to {args.out} and {args.json_out}")


if __name__ == "__main__":
    main()
