from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from html import escape
import re
from urllib.parse import quote, quote_plus, urlsplit

from languages import number, display_date, word, filename
from dashboard import dashboard
from recap import yearbook


RAW = "https://raw.githubusercontent.com/2twofactorauth3-star/profile-stats"


SOURCES = {
    "Modrinth": "https://modrinth.com/user/He3HaukaX",
    "SpigotMC.ru": "https://spigotmc.ru/resources/authors/he3haukax.64362/",
    "SpigotMC.org": "https://www.spigotmc.org/resources/authors/dsad12d.2078385/",
    "GitHub": "https://github.com/2twofactorauth3-star?tab=repositories",
}
HOSTS = {urlsplit(link).hostname for link in SOURCES.values()}


def metric_block(data, lang):
    formatted = number(sum(data["downloads"].values()), lang)
    rounded = Decimal(str(data["stars"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    stars = str(rounded).replace(".", "," if lang in ("ru", "es", "fr") else ".")
    reviews = str(data["reviews"]) + ("" if data["reviews_complete"] else "+")
    links = " · ".join(f'<a href="{url}">{name}</a>' for name, url in SOURCES.items())
    stats = [("resources", data["resources"]), ("reviews", reviews), ("ratings", data["ratings"])]
    row = " · ".join(f'{word(lang, key)} <strong dir="ltr">{val}</strong>' for key, val in stats)
    direction = ' dir="rtl"' if lang == "ar" else ""
    return (f'<p align="center"{direction}>\n'
            f'  <strong><span dir="ltr">{formatted}+</span> {word(lang, "downloads")}</strong> ({links})<br />\n'
            f'  {row} · ★ <strong dir="ltr">{stars}/5</strong>\n</p>')


def quotation(review, lang):
    text = review.get("text", "").strip()
    if not text:
        return ""
    body = escape(text).replace("\n", "<br />")
    if len(text) > 200:
        split = text.rfind(" ", 75, 150)
        if split == -1:
            split = 140
        lead = escape(text[:split].strip()).replace("\n", "<br />")
        rest = escape(text[split:].strip()).replace("\n", "<br />")
        return (f'<p dir="auto">{lead}…</p><details><summary>{word(lang, "more")}</summary>'
                f'<p dir="auto">{rest}</p></details>')
    return f'<p dir="auto">{body}</p>'


def rating_cards(items, lang):
    if len(items) != 4 or len({row["url"] for row in items}) != 4:
        raise ValueError("Expected four distinct ratings")
    title = word(lang, "titles")
    banner = ("https://readme-typing-svg.demolab.com?font=Unbounded&amp;weight=700&amp;size=14"
              "&amp;duration=1&amp;pause=1000&amp;color=FDBE00&amp;background=202731"
              "&amp;center=true&amp;vCenter=true&amp;repeat=false&amp;width=260&amp;height=32"
              "&amp;lines=" + quote_plus(title))
    heading = title if lang in ("ar", "zh") else f'<img src="{banner}" alt="{title}" />'
    lines = ['<table align="center">', f'  <tr><th colspan="2">{heading}</th></tr>']
    for i, item in enumerate(items):
        source = item["source"]
        link = item["url"]
        if source not in ("SpigotMC.ru", "SpigotMC.org") or not link.startswith(SOURCES[source].split("authors/")[0]):
            raise ValueError("Unexpected rating source")
        score = item["stars"]
        if score not in range(1, 6):
            raise ValueError("Invalid rating")
        day = display_date(datetime.fromtimestamp(item["stamp"], timezone.utc), lang)
        name, author = escape(item["name"]), escape(" ".join(item["author"].split()))
        url = escape(quote(link, safe=":/?=%-._~&+!#"))
        if i % 2 == 0:
            lines.append("  <tr>")
        lines.extend([
            '    <td width="50%" align="center" valign="top">',
            f'      <strong><a href="{url}">{name}</a></strong> · ⭐ <strong>{score}/5</strong><br />',
            f'      <sub>{author} · {source} · {day}</sub>{quotation(item, lang)}',
            '    </td>',
        ])
        if i % 2:
            lines.append("  </tr>")
    return "\n".join([*lines, "</table>"])


def release_table(data, lang):
    headers = word(lang, "columns").split(",")
    rows = ["<table>", "  <tr>" + "".join(f'<th width="{size}%">{word}</th>' for size, word in
            zip([20, 35, 25, 20], headers)) + "</tr>"]
    releases = data["releases"]
    if len(releases) != 5:
        raise ValueError("Incomplete release list")
    for item in releases:
        parsed = urlsplit(item["url"])
        if parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username:
            raise ValueError("Unexpected release URL")
        stamp = display_date(date.fromisoformat(item["date"]), lang)
        name, version, source = (escape(" ".join(item[key].split())) for key in ["name", "version", "source"])
        url = escape(quote(item["url"], safe=":/?=%-._~&+!"))
        rows.append(f'  <tr><td>{stamp}</td><td><strong>{name}</strong></td>'
                    f'<td><a href="{url}"><code>{version}</code></a></td><td>{source}</td></tr>')
    rows.append("</table>")
    return "\n".join(rows)


def graph(data, revision, lang):
    base = f"{RAW}/{revision}/data"
    text = word(lang, "notes")
    if data["stale"]:
        text += " · " + word(lang, "stale")
    direction = ' dir="rtl"' if lang == "ar" else ""
    return (f'<img src="{base}/{filename(lang)}" width="100%" alt="{word(lang, "alt")}" />\n'
            f'<p{direction}><sub>{text}</sub></p>\n\n' + dashboard(data, base, lang)
            + "\n\n" + yearbook(data, base, lang))


def blocks(data, revision, lang):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected a complete media revision")
    return {
        "metrics": metric_block(data, lang) + "\n\n" + rating_cards(data["recent"], lang),
        "releases": release_table(data, lang),
        "graph": graph(data, revision, lang),
    }


def marked(tag, text):
    return f"<!-- {tag} -->\n{text}\n<!-- /{tag} -->"


def refresh(content, data, revision, lang):
    for tag, text in blocks(data, revision, lang).items():
        pattern = rf"<!-- {tag} -->.*?<!-- /{tag} -->"
        content, n = re.subn(pattern, lambda _: marked(tag, text), content, flags=re.S)
        if n != 1:
            raise ValueError(f"Expected a single {tag} block")
    return content
