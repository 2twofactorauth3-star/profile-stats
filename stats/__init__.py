import json
import re
from decimal import Decimal
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from time import time

from spigot import ORG, RU

from . import catalog
from .builtbybit import builtbybit
from .platforms import github, modrinth
from .reviews import update_cache


ROOT = Path(__file__).resolve().parents[1] / "data"
SOURCES = {
    "ru": lambda agent: catalog.catalog(RU, agent),
    "org": lambda agent: catalog.catalog(ORG, agent),
    "modrinth": modrinth,
    "github": github,
    "builtbybit": builtbybit,
}


def cached_source(key, agent, stale, force):
    path = ROOT / f"{key}.json"
    if not force and path.exists() and time() - path.stat().st_mtime < 600:
        return json.loads(path.read_text(encoding="utf-8"))
    try:
        data = SOURCES[key](agent)
    except (HTTPException, OSError, TypeError, KeyError, ValueError, IndexError) as error:
        print(f"::warning::Cannot refresh {key}: {type(error).__name__} {getattr(error, 'code', '')}")
        stale.append(key)
        if not path.exists():
            raise
        return json.loads(path.read_text(encoding="utf-8"))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return data


def identity(name):
    return re.sub(r"[^\w]+", "", name.casefold())


def latest(records):
    seen = set()
    result = []
    for row in sorted(records, key=lambda it: it["stamp"], reverse=True):
        name = identity(row["name"])
        if name in seen:
            continue
        seen.add(name)
        date = datetime.fromtimestamp(row["stamp"], timezone.utc).date().isoformat()
        result.append(dict(date=date, name=row["name"], version=row["version"],
                           url=row["url"], source=row["source"]))
        if len(result) == 5:
            break
    return result


def summarize(data, agent, stale):
    projects = [title for platform in data.values() for title in platform["projects"]]
    records = [row for platform in data.values() for row in platform["releases"]]
    plugins = [row for row in records if row.get("plugin")]
    ratings = sum(row["ratings"] for row in plugins)
    if not ratings:
        raise ValueError("Missing plugin ratings")
    points = sum(row["ratings"] * Decimal(str(row["score"])) for row in plugins)
    pages = [r for r in records if r.get("plugin") or r["source"] == "SpigotMC.ru"]
    reviews, covered, recent, views = update_cache(pages, agent)
    downloads = {key: item["downloads"] for key, item in data.items()}
    if "modrinth" in stale:
        downloads["modrinth"] = 4500
    cached = "builtbybit" in stale
    return dict(bbb_views=data["builtbybit"]["views"], bbb_cached=cached,
                resources=len({identity(name) for name in projects}),
                listings=len(projects), ratings=ratings, stars=float(points / ratings),
                reviews=reviews, reviews_complete=covered == len(plugins),
                releases=latest(records), recent=recent,
                last_modrinth_downloads=data["modrinth"]["downloads"],
                downloads=downloads, stale=[k for k in stale if k != "builtbybit"],
                view_count=sum(views.values()), viewed=len(views),
                stars_github=data["github"].get("stars", 0), follows=data["modrinth"].get("follows", 0))


def collect(agent, force=False):
    stale = []
    data = {key: cached_source(key, agent, stale, force) for key in SOURCES}
    return summarize(data, agent, stale)
