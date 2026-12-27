import json
import re
import time
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen


FILE = Path(__file__).resolve().parents[1] / "data" / "reviews.json"
EXPIRY = 86400
REFRESH_LIMIT = 14
REVIEWS = re.compile(r'/reviews">\s*(?:Рецензии|Отзывы|Reviews)\s*\(([\d ,]+)\)\s*</a>')


def fetch(url, agent):
    request = Request(url, headers={"User-Agent": agent})
    with urlopen(request, timeout=12) as result:
        html = result.read().decode("utf-8")
    match = REVIEWS.search(html)
    if match:
        return int(match[1].replace(",", "").replace(" ", ""))
    if 'class="resourceTabDescription' in html and 'class="resourceTabReviews' not in html:
        return 0
    if 'data-template="xfrm_resource_view"' in html and '/reviews">' not in html:
        return 0
    raise ValueError("Missing reviews tab")


def update_cache(data, agent):
    results = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    now = time.time()
    failures = 0
    total = 0
    covered = 0
    refreshed = 0
    for url, rating_count in sorted(data, key=lambda row: results.get(row[0], {}).get('time', 0)):
        prior = results.get(url, {})
        expired = now - prior.get("time", 0) > EXPIRY
        changed = prior.get("ratings") != rating_count
        if (changed or (expired and refreshed < REFRESH_LIMIT)) and failures < 3:
            refreshed += 1
            try:
                count = fetch(url, agent)
                if count == 0 and rating_count:
                    raise ValueError("Missing review data")
                prior = dict(time=now, count=count, ratings=rating_count)
                results[url] = prior
                temp = FILE.with_suffix(".tmp")
                temp.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                temp.replace(FILE)
                failures = 0
            except (OSError, ValueError, HTTPException) as error:
                print(f"Review count unavailable for {url}: {error}")
                failures += 1
            time.sleep(1.2)
        if "count" in prior:
            total += prior["count"]
            if prior.get('ratings') == rating_count:
                covered += 1
    return total, covered
