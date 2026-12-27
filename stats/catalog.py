import re
import time
from datetime import datetime, timezone
from html import unescape
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from spigot import ROW, RU, parse_page


TITLE = re.compile(r'(?:data-tp-primary="on"|href="resources/[^"]+?/")>([^<]+)</a>')
VERSION = re.compile(r'<span class="(?:version|u-muted)">(.+?)</span>')
RATING = re.compile(r'itemprop="average">([\d.]+)|title="([\d.]+) зв')
COUNT = re.compile(r'(\d+) (?:rating|оцен)')
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def updated(row, russian):
    anchor = 'structItem-metaItem--lastUpdate' if russian else 'class="resourceUpdated"'
    update = row.split(anchor, 1)[1].split('</dl>', 1)[0]
    stamp = re.search(r'data-time="(\d+)"', update)
    if stamp:
        return int(stamp[1])
    date = re.search(r'title="([A-Z][a-z]{2}) (\d+), (\d+) at (\d+):(\d+) (AM|PM)"', update)
    if not date:
        raise ValueError("Missing update timestamp")
    month, day, year, hour, minute, half = date.groups()
    hour = int(hour) % 12 + (12 if half == "PM" else 0)
    value = datetime(int(year), MONTHS.index(month) + 1, int(day), hour, int(minute), tzinfo=timezone.utc)
    return int(value.timestamp())


def parse_resource(row, source):
    russian = source == RU
    domain = "spigotmc.ru" if russian else "www.spigotmc.org"
    href = re.search(r'href="(/?resources/[^"]+?\.\d+/)"', row)
    title = TITLE.search(row)
    version = VERSION.search(row)
    rating = RATING.search(row)
    number = COUNT.search(row)
    if not all([href, title, version, rating, number]):
        raise ValueError("Incomplete Spigot resource")
    name = re.search(r'[\w-]+', unescape(title[1]))[0]
    count = int(number[1])
    mean = float(rating[1] or rating[2])
    if not 0 <= mean <= 5 or (count and mean < 1):
        raise ValueError("Invalid resource rating")
    plugin = "Плагины / Minecraft" in row if russian else '/categories/' in row
    if not plugin:
        name = unescape(title[1]).split(" | ")[0].split(",")[0][:60]
    return dict(name=name, version=unescape(version[1]), url=urljoin(f"https://{domain}/", href[1]),
                stamp=updated(row, russian), source="SpigotMC.ru" if russian else "SpigotMC.org",
                ratings=count, score=mean, plugin=plugin)


def catalog(source, agent):
    page = last = 1
    counts, records = {}, []
    while page <= last:
        url = source if page == 1 else f"{source}?page={page}"
        with urlopen(Request(url, headers={"User-Agent": agent}), timeout=15) as result:
            html = result.read().decode("utf-8")
        pages, batch = parse_page(source, html, page)
        if (page > 1 and last != pages) or counts.keys() & batch.keys():
            raise ValueError("Invalid Spigot pagination")
        counts.update(batch)
        records.extend(parse_resource(row, source) for row in ROW.split(html)[2::2])
        last = pages
        page += 1
        if page <= last:
            time.sleep(1)
    if not any(counts.values()):
        raise ValueError("Missing download data")
    return dict(downloads=sum(n or 0 for n in counts.values()), projects=[r["name"] for r in records],
                releases=records)
