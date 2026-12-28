from datetime import datetime, timezone
from html import unescape
import re
from time import sleep
from urllib.parse import urljoin, urlsplit

from .telegram import page


BASE = "https://builtbybit.com"
AUTHOR = BASE + "/creators/he3haukax.586493/"
RESOURCE = re.compile(r"/resources/[\w-]+\.(\d+)/")
LINK = re.compile(r"""<a\b[^>]*?\bhref=["']([^"']+)["']""", re.I)


def text(html):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", html)).split())


def catalog(agent):
    expected = None
    result = {}
    pending = {AUTHOR}
    seen = set()
    while pending:
        url = pending.pop()
        if seen:
            sleep(1)
        if len(seen) >= 50:
            raise ValueError("Too many catalog pages")
        seen.add(url)
        body = page(url, agent)
        if "he3haukax" not in body.lower():
            raise ValueError("Missing BuiltByBit creator")
        count = re.search(r"\b([\d,]+) resources?\s+[\d,]+ purchases?", text(body), re.I)
        if count:
            expected = int(count[1].replace(",", ""))
        for href in LINK.findall(body):
            target = urljoin(url, unescape(href))
            parsed = urlsplit(target)
            if parsed.hostname != "builtbybit.com":
                continue
            match = RESOURCE.fullmatch(parsed.path)
            if match:
                result[match[1]] = BASE + parsed.path
            if re.fullmatch(re.escape(AUTHOR) + r"(?:page-\d+/?|\?page=\d+)", target) and target not in seen:
                pending.add(target)
    if not result or (expected is not None and len(result) != expected):
        raise ValueError("Incomplete public catalog")
    return result


def resource(body, url):
    if not re.search(r"/members/(?:he3haukax\.)?586493/", body, re.I):
        raise ValueError("Unverified BuiltByBit author")
    heading = re.search(r"<h1\b[^>]*>(.*?)</h1>", body, re.I | re.S)
    if not heading:
        raise ValueError("Missing resource title")
    title = text(heading[1])
    match = re.fullmatch(r"(.+?)\s+v(\S.*)", title)
    name, version = match.groups() if match else (title, "")
    fields = text(body)
    stats = re.search(r"\b([\d,]+) Views? (?:[\d,]+ Purchases? )?([\d,]+) Downloads?\b", fields, re.I)
    if not stats or not name or "N/A Published" in fields:
        raise ValueError("Missing public counters")
    views, downloads = (int(value.replace(",", "")) for value in stats.groups())
    dates = re.findall(r"([A-Z][a-z]{2} \d{1,2}, \d{4}) (?:Published|Updated)\b", fields)
    date = datetime.strptime(dates[-1], "%b %d, %Y").date().isoformat() if dates else None
    return dict(name=name, url=url, version=version, date=date, downloads=downloads, views=views)


def summary(items):
    releases = []
    for item in items:
        if item["date"] and item["version"]:
            day = datetime.fromisoformat(item["date"]).replace(tzinfo=timezone.utc)
            releases.append(dict(name=item["name"], url=item["url"], version=item["version"],
                                 stamp=int(day.timestamp()), source="BuiltByBit"))
    return dict(items=items, projects=[r["name"] for r in items], releases=releases,
                downloads=sum(r["downloads"] for r in items), views=sum(r["views"] for r in items))


def builtbybit(agent):
    items = []
    for url in catalog(agent).values():
        sleep(1)
        items.append(resource(page(url, agent), url))
    return summary(items)
