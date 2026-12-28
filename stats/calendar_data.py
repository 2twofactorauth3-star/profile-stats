from collections import Counter
from datetime import date
from http.client import HTTPException
from pathlib import Path
import json
import re

from github_releases import OWNER
from .telegram import page


PATH = Path(__file__).resolve().parents[1] / "data" / "calendar.json"


def parse_calendar(html, year):
    daily = re.findall(r'data-date="(\d{4}-\d\d-\d\d)"[^>]*></td>\s*'
                       r'<tool-tip[^>]*>(No|[\d,]+) contributions? on', html)
    total = re.search(r'([\d,]+)\s+contributions?\s+in\s+' + str(year), html)
    records = {date.fromisoformat(day): int(value.replace(",", "")) if value != "No" else 0
               for day, value in daily if day.startswith(str(year))}
    if not total or len(records) != date(year, 12, 31).timetuple().tm_yday:
        raise ValueError("Incomplete contribution calendar")
    if sum(records.values()) != int(total[1].replace(",", "")):
        raise ValueError("Inconsistent contribution calendar")
    months = Counter()
    for day, count in records.items():
        months[day.month] += count
    return dict(months=[months[i] for i in range(1, 13)], days=sum(v > 0 for v in records.values()))


def calendars(today, agent):
    results = json.loads(PATH.read_bytes()) if PATH.exists() else {}
    partial = False
    for year in range(2025, today.year + 1):
        try:
            url = f"https://github.com/users/{OWNER}/contributions?from={year}-01-01&to={year}-12-31"
            results[str(year)] = parse_calendar(page(url, agent), year)
        except (ValueError, OSError, HTTPException) as error:
            print(f"::warning::GitHub calendar unavailable for {year} ({type(error).__name__})")
            partial = True
    PATH.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results, partial
