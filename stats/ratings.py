from datetime import datetime, timezone
from html import unescape
from pathlib import Path
import json
import re


LATEST = Path(__file__).resolve().parents[1] / "data" / "latest.json"


def required(pattern, text):
    match = re.search(pattern, text)
    if not match:
        raise ValueError("Missing rating field")
    return unescape(match[1])


def org_date(row):
    stamp = re.search(r'data-time="(\d+)"', row)
    if stamp:
        return int(stamp[1])
    raw = required(r'class="DateTime" title="([^"]+)"', row)
    when = datetime.strptime(raw, "%b %d, %Y at %I:%M %p")
    return int(when.replace(tzinfo=timezone.utc).timestamp())


def parse_ratings(html, plugin):
    russian = plugin["source"] == "SpigotMC.ru"
    prefix = 'id="resource-review-' if russian else '<li id="review-'
    rows = html.split(prefix)[1:]
    if not rows:
        raise ValueError("Missing public ratings")
    items = []
    for row in rows:
        if russian:
            anchor = required(r'^(\d+)"', row)
            author = required(r'<meta itemprop="name" content="([^"]+)"', row)
            score = required(r'ratingStars[^>]*title="([1-5])(?:\.00)? зв', row)
            stamp = int(required(r'<time[^>]+data-time="(\d+)"', row))
            fragment = "resource-review-" + anchor
        else:
            anchor = required(r'^(\d+-\d+)"', row)
            author = required(r'data-author="([^"]+)"', row)
            score = required(r'class="ratings" title="([1-5])(?:\.0+)?"', row)
            stamp = org_date(row)
            fragment = "review-" + anchor
        items.append(dict(name=plugin["name"], url=plugin["url"] + "#" + fragment,
                          author=author, stars=int(score), stamp=stamp, source=plugin["source"]))
    return items


def newest(items):
    unique = {item["url"]: item for item in items}
    return sorted(unique.values(), key=lambda row: (row["stamp"], row["url"]), reverse=True)[:4]


def save_recent(entries, unavailable):
    if LATEST.exists():
        previous = json.loads(LATEST.read_bytes())
        entries.extend(row for row in previous if row["url"].split("#")[0] in unavailable)
    result = newest(entries)
    if len(result) != 4:
        raise ValueError("Incomplete list of recent ratings")
    value = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    LATEST.write_text(value, encoding="utf-8")
    return result
