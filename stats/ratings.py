from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import json
import re


LATEST = Path(__file__).resolve().parents[1] / "data" / "latest.json"


class ReviewText(HTMLParser):
    def __init__(self, russian):
        super().__init__()
        self.tag = "div" if russian else "blockquote"
        self.marker = "message-body" if russian else "ugc"
        self.depth = 0
        self.done = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if self.done:
            return
        fields = dict(attrs)
        if tag == self.tag and (self.depth or self.marker in fields.get("class", "").split()):
            self.depth += 1
        if self.depth and tag in ("p", "br", "li"):
            self.parts.append("\n")
        if self.depth and tag == "img" and "smilie" in fields.get("class", ""):
            self.parts.append(fields.get("alt", ""))

    def handle_endtag(self, tag):
        if self.depth and tag == self.tag:
            self.depth -= 1
            self.done = self.depth == 0

    def handle_data(self, data):
        if self.depth:
            self.parts.append(data)


def review_body(row, russian):
    parser = ReviewText(russian)
    parser.feed(row.split('class="message-responses', 1)[0].split('class="messageResponse', 1)[0])
    parser.close()
    if not parser.done:
        return ""
    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    return "\n".join(line for line in lines if line)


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
        items.append(dict(name=plugin["name"], url=plugin["url"] + "#" + fragment, text=review_body(row, russian),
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
