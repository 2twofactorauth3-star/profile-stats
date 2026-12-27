import re
from html import unescape


ORG = "https://www.spigotmc.org/resources/authors/dsad12d.2078385/"
RU = "https://spigotmc.ru/resources/authors/he3haukax.64362/"
ROW = re.compile(r'(?:js-resourceListItem-|id="resource-)(\d+)"')
DOWNLOADS = re.compile(r"<dt>(?:Скачивания|Downloads:)</dt>\s*<dd>([^<]*)</dd>")


def parse_page(source, html, page):
    if source == RU:
        title = "Ресурсы пользователя He3HaukaX"
        pagination = r'pageNavSimple-el--current"[^>]*>\s*(\d+) из (\d+)'
    else:
        title = "Resources from dsad12d"
        pagination = r'pageNavHeader">Page (\d+) of (\d+)'
    nav = re.search(pagination, html)
    if not nav or int(nav[1]) != page or f">{title}</h1>" not in html:
        raise ValueError("Unexpected author or page")
    last = int(nav[2])
    rows = ROW.split(html)
    ids = rows[1::2]
    if not page <= last <= 100 or not ids or (page < last and len(ids) != 20):
        raise ValueError("Incomplete page")
    counts = {}
    for key, row in zip(ids, rows[2::2]):
        if key in counts:
            raise ValueError("Duplicate resource")
        values = DOWNLOADS.findall(row)
        if not values and source == RU and ">Платно</span>" in row:
            counts[key] = None
            continue
        if len(values) != 1:
            raise ValueError("Missing or ambiguous download count")
        value = unescape(values[0]).strip()
        if not re.fullmatch(r"\d+([,\s]\d{3})*", value):
            raise ValueError("Invalid download count")
        counts[key] = int(re.sub(r"[,\s]", "", value))
    return last, counts
