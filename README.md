# Zillow

US real-estate listings.

## What this is

Python scraper that collects structured data from **Zillow**. Pages are fetched, parsed, and written to a JSON/CSV dataset.

## Script

- `zillow_scraper.py` — entry point.

Run:

```bash
python zillow_scraper.py
```

You may need to `pip install` the libraries the script imports (requests / httpx / playwright / selenium / pandas / beautifulsoup4 — see the top of the script).

## Data

- `zillow_raw_data.json` — scraped output (~42.7 MB).

> **Note:** the original dataset was 616.8 MB. It has been truncated to ~42.7 MB for this repository (GitHub has a 100 MB per-file limit). Truncation strategy: `truncated_array(102_of_1002)`.

## Status

Personal scraping project. Code is provided as-is.

## Notes

- This project was written for educational purposes.
- Respect the target site's `robots.txt` and terms of service before re-running.
