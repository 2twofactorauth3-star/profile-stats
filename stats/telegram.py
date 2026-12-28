from datetime import datetime, timedelta, timezone
from decimal import Decimal
import re
import time
from urllib.request import Request, urlopen


MSK = timezone(timedelta(hours=3))
URL = "https://t.me/s/hplugin"
POST = re.compile(r'data-post="hplugin/(\d+)"', re.I)
COUNT = re.compile(r'class="tgme_widget_message_views">([^<]+)</span>')
BEFORE = re.compile(r'data-before="(\d+)"')


def number(label):
    text = label.strip().upper().replace(" ", "").replace(",", ".")
    multiplier = {"K": 1000, "M": 1000000, "B": 1000000000}
    if not re.fullmatch(r"\d+(?:\.\d+)?[KMB]?", text):
        raise ValueError("Invalid Telegram count")
    return int(Decimal(text.rstrip("KMB")) * multiplier.get(text[-1], 1))


def posts(html):
    parts = POST.split(html)
    if len(parts) < 3:
        raise ValueError("Telegram did not return the channel archive")
    for key, body in zip(parts[1::2], parts[2::2]):
        count = COUNT.search(body)
        date = re.search(r'<time datetime="([^"]+)"', body)
        if not count:
            continue
        if not date:
            raise ValueError(f"No public counter or date for post {key}")
        yield int(key), (number(count[1]), datetime.fromisoformat(date[1]).astimezone(MSK).date().isoformat())


def page(url, agent):
    request = Request(url, headers={"User-Agent": agent})
    with urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8")


def by_year(seen):
    years = {}
    for key, (views, stamp) in sorted(seen.items()):
        year = stamp[:4]
        month = int(stamp[5:7]) - 1
        row = years.setdefault(year, dict(months=[0] * 12, readership=[0] * 12, views=0, peak_views=-1))
        row["months"][month] += 1
        row["readership"][month] += views
        row["views"] += views
        if views > row["peak_views"]:
            row.update(peak=key, peak_views=views)
    return years


def archive(agent):
    before = None
    seen = {}
    listed = set()
    followers = 0
    for _ in range(250):
        html = page(URL if before is None else f"{URL}?before={before}", agent)
        if not before:
            match = re.search(r'counter_value">([^<]+)</span>\s*<span class="counter_type">subscribers', html)
            if match:
                followers = number(match[1])
        listed.update(map(int, POST.findall(html)))
        for key, entry in posts(html):
            seen.setdefault(key, entry)
        link = BEFORE.search(html)
        if not link:
            break
        if before and int(link[1]) >= before:
            raise ValueError("Repeated Telegram cursor")
        before = int(link[1])
        time.sleep(1.2)
    else:
        raise ValueError("Unfinished Telegram archive")
    if not seen or min(listed) > 1:
        raise ValueError("Incomplete Telegram archive")
    peak = max(seen, key=lambda n: seen[n][0])
    return dict(posts=len(seen), views=sum(v[0] for v in seen.values()), subscribers=followers,
                first=min(listed), last=max(seen), start=seen[min(seen)][1], end=seen[max(seen)][1],
                without_counter=len(listed) - len(seen),
                peak=peak, peak_views=seen[peak][0], years=by_year(seen))
