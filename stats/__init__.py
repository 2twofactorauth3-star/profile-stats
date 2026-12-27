import json
import re
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from time import time

from spigot import ORG, RU

from . import catalog
from .platforms import github, modrinth
from .reviews import update_cache


ROOT = Path(__file__).resolve().parents[1] / "data"
SOURCES = {
    "ru": lambda agent: catalog.catalog(RU, agent),
    "org": lambda agent: catalog.catalog(ORG, agent),
    "modrinth": modrinth,
    "github": github,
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


def latest(records, distinct):
    seen = set()
    result = []
    for row in sorted(records, key=lambda it: it["stamp"], reverse=True):
        name = identity(row["name"])
        version = row["version"].casefold().removeprefix("v")
        key = name if distinct else (name, version)
        if key in seen:
            continue
        seen.add(key)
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
    points = sum(row["ratings"] * row["score"] for row in plugins)
    reviews, covered = update_cache([(r["url"], r["ratings"]) for r in plugins], agent)
    downloads = {key: item["downloads"] for key, item in data.items()}
    if "modrinth" in stale:
        downloads["modrinth"] = 4500
    return dict(resources=len({identity(name) for name in projects}),
                listings=len(projects), ratings=ratings, stars=round(points / ratings, 2),
                reviews=reviews, reviews_complete=covered == len(plugins),
                releases=latest(records, True), all_releases=latest(records, False),
                downloads=downloads, stale=stale)


def collect(agent, force=False):
    stale = []
    data = {key: cached_source(key, agent, stale, force) for key in SOURCES}
    return summarize(data, agent, stale)
