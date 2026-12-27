import json
import re
import time
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

from .ratings import parse_ratings, save_recent


FILE = Path(__file__).resolve().parents[1] / "data" / "reviews.json"
EXPIRY = 86400
REFRESH_LIMIT = 14
REVIEWS = re.compile(r'/reviews">\s*(?:Рецензии|Отзывы|Reviews)\s*\(([\d ,]+)\)\s*</a>')


def fetch(plugin, agent):
    request = Request(plugin["url"], headers={"User-Agent": agent})
    with urlopen(request, timeout=12) as result:
        html = result.read().decode("utf-8")
    match = REVIEWS.search(html)
    views = re.search(r'<dt>Просмотры</dt>\s*<dd>([\d\s]+)</dd>', html)
    total = int("".join(views[1].split())) if views else None
    if match:
        count = int(match[1].replace(",", "").replace(" ", ""))
        return count, parse_ratings(html, plugin) if count and plugin["plugin"] else [], total
    if 'class="resourceTabDescription' in html and 'class="resourceTabReviews' not in html:
        return 0, [], total
    if 'data-template="xfrm_resource_view"' in html and '/reviews">' not in html:
        return 0, [], total
    raise ValueError("Missing reviews tab")


def update_cache(data, agent):
    results = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    now = time.time()
    failures = {}
    recent = []
    views = {}
    unavailable = set()
    total = 0
    covered = 0
    refreshed = 0
    for plugin in sorted(data, key=lambda row: results.get(row["url"], {}).get("time", 0)):
        url, rating_count, site = plugin["url"], plugin["ratings"], plugin["source"]
        prior = results.get(url, {})
        expired = now - prior.get("time", 0) > EXPIRY
        changed = prior.get("ratings") != rating_count
        rated = bool(rating_count or prior.get("count"))
        if (site == "SpigotMC.ru" or rated or changed or (expired and refreshed < REFRESH_LIMIT)) and failures.get(site, 0) < 3:
            if not rated:
                refreshed += 1
            try:
                count, entries, value = fetch(plugin, agent)
                if count == 0 and rating_count:
                    raise ValueError("Missing review data")
                recent.extend(entries)
                prior = dict(time=now, count=count, ratings=rating_count, views=value if value is not None else prior.get("views"))
                results[url] = prior
                failures[site] = 0
            except (OSError, ValueError, HTTPException) as error:
                print(f"Review count unavailable for {url}: {error}")
                failures[site] = failures.get(site, 0) + 1
                unavailable.add(url)
            time.sleep(1.2)
        elif rated:
            unavailable.add(url)
        if site == "SpigotMC.ru" and prior.get("views") is not None:
            views[url] = prior["views"]
        if plugin["plugin"] and "count" in prior:
            total += prior["count"]
            if prior.get('ratings') == rating_count:
                covered += 1
    if unavailable:
        print(f"::warning::Using cached data for {len(unavailable)} review pages")
    latest = save_recent(recent, unavailable)
    temp = FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(FILE)
    return total, covered, latest, views
