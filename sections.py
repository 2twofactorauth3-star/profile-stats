from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from html import escape
import re
from urllib.parse import quote, quote_plus, urlsplit

RAW = "https://raw.githubusercontent.com/2twofactorauth3-star/profile-stats"


SOURCES = {
    "Modrinth": "https://modrinth.com/user/He3HaukaX",
    "SpigotMC.ru": "https://spigotmc.ru/resources/authors/he3haukax.64362/",
    "SpigotMC.org": "https://www.spigotmc.org/resources/authors/dsad12d.2078385/",
    "GitHub": "https://github.com/2twofactorauth3-star?tab=repositories",
}
HOSTS = {urlsplit(link).hostname for link in SOURCES.values()}


def metric_block(data, ru):
    total = sum(data['downloads'].values())
    formatted = f"{total:,}".replace(",", "\u202f" if ru else ",")
    rounded = Decimal(str(data["stars"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    stars = str(rounded).replace(".", "," if ru else ".")
    reviews = str(data["reviews"]) + ("" if data["reviews_complete"] else "+")
    if ru:
        title = f"{formatted}+ скачиваний"
    else:
        title = f"{formatted}+ downloads"
    links = " · ".join(f'<a href="{url}">{name}</a>' for name, url in SOURCES.items())
    if ru:
        row = f"Опубликовано ресурсов <strong>{data['resources']}</strong> · Отзывов <strong>{reviews}</strong>"
        rating = f"★ <strong>{stars}/5</strong> · Оценок <strong>{data['ratings']}</strong>"
    else:
        row = f"<strong>{data['resources']}</strong> published resources · <strong>{reviews}</strong> reviews"
        rating = f"★ <strong>{stars}/5</strong> from <strong>{data['ratings']}</strong> ratings"
    return f'''<p align="center">
  <strong>{title}</strong> ({links})<br />
  {row} · {rating}
</p>'''


def rating_cards(items, ru):
    if len(items) != 4 or len({row["url"] for row in items}) != 4:
        raise ValueError("Expected four distinct ratings")
    title = "Последние оценки" if ru else "Latest ratings"
    banner = ("https://readme-typing-svg.demolab.com?font=Unbounded&amp;weight=700&amp;size=14"
              "&amp;duration=1&amp;pause=1000&amp;color=FDBE00&amp;background=202731"
              "&amp;center=true&amp;vCenter=true&amp;repeat=false&amp;width=260&amp;height=32"
              "&amp;lines=" + quote_plus(title))
    lines = ['<table align="center">', f'  <tr><th colspan="2"><img src="{banner}" alt="{title}" /></th></tr>']
    for i, item in enumerate(items):
        source = item["source"]
        link = item["url"]
        if source not in ("SpigotMC.ru", "SpigotMC.org") or not link.startswith(SOURCES[source].split("authors/")[0]):
            raise ValueError("Unexpected rating source")
        score = item["stars"]
        if score not in range(1, 6):
            raise ValueError("Invalid rating")
        day = datetime.fromtimestamp(item["stamp"], timezone.utc).strftime("%d.%m.%Y" if ru else "%d %b %Y")
        name, author = escape(item["name"]), escape(" ".join(item["author"].split()))
        url = escape(quote(link, safe=":/?=%-._~&+!#"))
        if i % 2 == 0:
            lines.append("  <tr>")
        lines.extend([
            '    <td width="50%" align="center">',
            f'      <strong><a href="{url}">{name}</a></strong> · ⭐ <strong>{score}/5</strong><br />',
            f'      <sub>{author} · {source} · {day}</sub>',
            '    </td>',
        ])
        if i % 2:
            lines.append("  </tr>")
    return "\n".join([*lines, "</table>"])


def release_table(data, ru):
    headers = ("Дата", "Проект", "Версия", "Площадка") if ru else ("Date", "Project", "Version", "Platform")
    rows = ["<table>", "  <tr>" + "".join(f'<th width="{size}%">{word}</th>' for size, word in
            zip([20, 35, 25, 20], headers)) + "</tr>"]
    releases = data["releases"]
    if len(releases) != 5:
        raise ValueError("Incomplete release list")
    for item in releases:
        parsed = urlsplit(item["url"])
        if parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username:
            raise ValueError("Unexpected release URL")
        stamp = date.fromisoformat(item["date"]).strftime("%d.%m.%Y" if ru else "%d %b %Y")
        name, version, source = (escape(" ".join(item[key].split())) for key in ["name", "version", "source"])
        url = escape(quote(item["url"], safe=":/?=%-._~&+!"))
        rows.append(f'  <tr><td>{stamp}</td><td><strong>{name}</strong></td>'
                    f'<td><a href="{url}"><code>{version}</code></a></td><td>{source}</td></tr>')
    rows.append("</table>")
    return "\n".join(rows)


def graph(data, revision, ru):
    name = "downloads-ru.png" if ru else "downloads.png"
    alt = "Общее число скачиваний за последние 30 дней" if ru else "Total downloads over the last 30 days"
    text = (
        "Ресурсы с одинаковым названием на разных площадках учитываются один раз. "
        "Отзывы и оценки плагинов собраны на SpigotMC.ru и SpigotMC.org."
        if ru else
        "Each resource is counted once across platforms by name. "
        "Plugin reviews and ratings come from SpigotMC.ru and SpigotMC.org."
    )
    if data["stale"]:
        text += (" График отражает последний полный замер." if ru else " The chart shows the last complete reading.")
    return f'<img src="{RAW}/{revision}/data/{name}" width="100%" alt="{alt}" />\n\n<sub>{text}</sub>'


def blocks(data, revision, ru):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected a complete media revision")
    return {
        "metrics": metric_block(data, ru) + "\n\n" + rating_cards(data["recent"], ru),
        "releases": release_table(data, ru),
        "graph": graph(data, revision, ru),
    }


def marked(tag, text):
    return f"<!-- {tag} -->\n{text}\n<!-- /{tag} -->"


def refresh(content, data, revision, ru):
    for tag, text in blocks(data, revision, ru).items():
        pattern = rf"<!-- {tag} -->.*?<!-- /{tag} -->"
        content, n = re.subn(pattern, lambda _: marked(tag, text), content, flags=re.S)
        if n != 1:
            raise ValueError(f"Expected a single {tag} block")
    return content
