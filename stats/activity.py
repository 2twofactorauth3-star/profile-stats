from datetime import datetime, timedelta, timezone
from html import unescape
from http.client import HTTPException
from pathlib import Path
import json
import re
import time

from . import identity
from .ratings import org_date
from .telegram import archive, page


DATA = Path(__file__).resolve().parents[1] / "data"
MSK = timezone(timedelta(hours=3))


def versions(html, russian):
    pattern = r'<td class="dataList-cell">\s*([^<]+)</td>' if russian else r'<td class="version">\s*([^<]+)</td>'
    for row in html.split("<tr ")[1:]:
        version = re.search(pattern, row)
        if not version:
            continue
        if russian:
            stamp = re.search(r'data-time="(\d+)"', row)
            if not stamp:
                raise ValueError("Missing version date")
            when = int(stamp[1])
        else:
            when = org_date(row)
        yield unescape(version[1]).strip(), when


def get_history(agent, resources, first):
    path = DATA / "versions.json"
    previous = json.loads(path.read_bytes()) if path.exists() else {}
    stored = {}
    incomplete = False
    for item in resources:
        if item["stamp"] < first:
            continue
        key = item["url"]
        old = previous.get(key)
        if old and item["stamp"] == old["updated"] and old["version"] == item["version"]:
            stored[key] = old
            continue
        try:
            html = page(key + "history", agent)
            records = list(versions(html, item["source"] == "SpigotMC.ru"))
            if not records:
                raise ValueError("No version history")
            stored[key] = dict(updated=item["stamp"], version=item["version"], records=records)
        except (ValueError, HTTPException, OSError):
            incomplete = True
            if old:
                stored[key] = old
        time.sleep(1.2)
    save(path, stored)
    return stored, incomplete


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def activity(stats, agent):
    today = datetime.now(MSK).date()
    start = today - timedelta(days=29)
    epoch = int(datetime.combine(start, datetime.min.time(), MSK).timestamp())
    sources = [json.loads((DATA / f"{key}.json").read_bytes()) for key in ("ru", "org", "github", "modrinth")]
    rows = [r for source in sources for r in source["releases"]]
    spigot = [r for r in rows if r["source"].startswith("SpigotMC.")]
    history, partial = get_history(agent, spigot, epoch)
    events = {}
    for item in rows:
        identified = identity(item["name"])
        versions_found = history.get(item["url"], {}).get("records", [])
        for version, stamp in [*versions_found, (item["version"], item["stamp"])]:
            if stamp < epoch:
                continue
            key = identified, version.strip().casefold().removeprefix("v")
            events[key] = min(stamp, events.get(key, stamp))
    counts = [0] * 30
    for stamp in events.values():
        day = datetime.fromtimestamp(stamp, MSK).date()
        if start <= day <= today:
            counts[(day - start).days] += 1
    stats["activity"] = dict(start=start.isoformat(), days=counts, projects=len({k[0] for k in events}),
                             partial=partial or bool(stats["stale"]))
    path = DATA / "telegram.json"
    try:
        channel = archive(agent)
        save(path, channel)
    except (ValueError, OSError, HTTPException) as error:
        print(f"::warning::Telegram unavailable ({type(error).__name__}), keeping previous totals")
        channel = json.loads(path.read_bytes())
        channel["cached"] = True
    stats["telegram"] = channel
