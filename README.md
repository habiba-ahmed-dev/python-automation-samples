# python-automation-samples

Standalone sample Python scripts for common automation tasks: scraping one table from a public page, cleaning a messy CSV or Excel file, and pulling data from a public API. They are examples to read, run and adapt, not a record of client work. The CSV examples run with nothing extra installed; `clean_data.py` needs `openpyxl` only when the input is an `.xlsx` file.

| Script | What it does |
| --- | --- |
| `scrape_table.py` | Reads one HTML table from a public page and saves it as CSV. It checks `robots.txt` first and sends a normal user agent. |
| `clean_data.py` | Cleans a messy CSV or Excel file: trims spaces, drops empty rows, removes duplicate rows, and normalises dates to `YYYY-MM-DD`. |
| `api_to_csv.py` | Calls a public API (Open-Meteo, no key needed) and saves the answer as JSON and CSV, with retries when the request fails. |

## Requirements

- Python 3.8 or newer.
- `scrape_table.py` and `api_to_csv.py`: nothing else.
- `clean_data.py`: reads CSV out of the box. To read `.xlsx` files it needs `openpyxl` (`pip install openpyxl`).

## How to run them

Scrape a table from a public page:

```
python3 scrape_table.py --url "https://en.wikipedia.org/wiki/List_of_countries_by_population_(United_Nations)" --out countries.csv
```

Clean a messy sheet (there is a sample file in this repo):

```
python3 clean_data.py --in messy_orders_sample.csv --out orders_clean.csv
```

Call an API and save the result:

```
python3 api_to_csv.py --out weather.csv
```

Each script prints what it did and where it wrote the file. `clean_data.py` also writes a short report of how many rows it removed and which columns it changed.

## Notes

- Only public pages and public APIs. `scrape_table.py` stops if `robots.txt` does not allow the page.
- No keys, no logins, no personal data in this repo. The sample files are made up.
