from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from PIL import Image, ImageDraw

from cards import Card, GOLD, PINK, GREEN, BLUE, WHITE, MUTED, font, grid, star
from languages import number, word
from download_counts import ranking, delta_text
from view_totals import total_views, view_counts


def rating(data, lang):
    score = Decimal(str(data["stars"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return str(score).replace(".", "," if lang in ("ru", "es", "fr") else ".") + "/5"


def distribution(card, parts, y):
    total = sum(v for _, v, _ in parts)
    cursor = 45
    for _, value, color in parts:
        width = round(910 * value / max(1, total))
        if width > 6:
            card.pen.rounded_rectangle((cursor, y, cursor + width - 6, y + 15), 6, color)
        cursor += width


def downloads(stats, history, lang):
    start = max(history) - timedelta(days=29)
    dates = sorted(day for day in history if day >= start)
    series = [history[d][-1] for d in dates]
    total = number(sum(stats["downloads"].values()), lang) + "+"
    changes = stats.get("download_changes", {})
    note = stats.get("change_period", "")
    if changes and not stats["stale"]:
        note = f'{sum(changes.values()):+d}  ·  {note}'
    card = Card(word(lang, "volume"), total, note, GOLD, "download")
    colors = {"modrinth": GREEN, "ru": PINK, "org": BLUE, "github": GOLD, "builtbybit": "#66e3e1"}
    rows = ranking(stats)
    parts = [(name, count, colors[key]) for key, name, count, _ in rows]
    chart = len(dates) >= 3
    distribution(card, parts, 173 if chart else 211)
    if chart:
        span = (dates[-1] - dates[0]).days
        positions = [(day - dates[0]).days / span for day in dates]
        card.plot(series, [], positions, bottom=292)
    width = 930 / len(rows)
    for i, (key, name, count, change) in enumerate(rows):
        x = 35 + (i + 0.5) * width
        y = 332 if chart else 288
        card.text(x, y, name, 23, colors[key], "mm", limit=width - 10)
        amount = number(count, lang).replace("\u202f", " ")
        delta = delta_text(change, lang).replace("\u202f", " ")
        size = 27 if chart else 29
        while font("Unbounded-Medium", size).getlength(f"{amount} {delta}") > width - 10:
            size -= 1
        face = font("Unbounded-Medium", size)
        left = x - face.getlength(f"{amount} {delta}") / 2
        tint = MUTED if not change else GREEN if change > 0 else PINK
        card.text(left, y + 42, amount, size, WHITE)
        card.text(left + face.getlength(amount + " "), y + 42, delta, size, tint)
    return card


def recent(data, lang):
    info = data["activity"]
    start = date.fromisoformat(info["start"])
    values = info["days"]
    total = str(sum(values)) + ("+" if info["partial"] else "")
    peak = start + timedelta(days=values.index(max(values)))
    note = f'{word(lang, "high")}  ·  {peak:%d.%m}  ·  {max(values)}' if max(values) else ""
    card = Card(word(lang, "recent"), total, note, PINK, "pulse")
    card.plot(values, [(i, f"{start + timedelta(days=i):%d.%m}") for i in (0, 7, 14, 21, 29)])
    return card


def audience(data, lang):
    tg = data["telegram"]
    count = number(total_views(data), lang)
    changes = data.get("view_changes", {})
    note = delta_text(sum(changes.values()), lang) if changes else ""
    if note:
        note += "  ·  " + data["view_period"]
    card = Card(word(lang, "audience"), count, note, BLUE, "views")
    measured, estimates = view_counts(data)
    colors = {"Telegram": "#bc9afa", "SpigotMC.ru": PINK, "Modrinth": GREEN,
              "SpigotMC.org": BLUE, "GitHub": GOLD, "BuiltByBit": "#66e3e1"}
    parts = [(name, value, colors[name]) for name, value in {**measured, **estimates}.items()]
    distribution(card, parts, 183)
    card.text(44, 236, word(lang, "counters"), 23, limit=421)
    card.text(520, 236, word(lang, "modeled"), 23, limit=433)
    card.pen.line((492, 225, 492, 385), "#213246", 2)
    for i, (name, value, color) in enumerate(parts):
        direct = i < len(measured)
        x = 45 if direct else 518
        y = 274 + 42 * (i if direct else i - len(measured))
        card.text(x, y, name, 23, color, limit=182)
        label = number(value, lang).replace("\u202f", " ")
        change = changes.get(name)
        delta = delta_text(change, lang).replace("\u202f", " ")
        size = 24
        while font("Unbounded-Medium", size).getlength(f"{label} {delta}") > 240:
            size -= 1
        tint = MUTED if not change else GREEN if change > 0 else PINK
        left = x + 435 - font("Unbounded-Medium", size).getlength(delta)
        card.text(left - 8, y, label, size, WHITE, "rm")
        card.text(left, y, delta, size, tint)
    stats = f'{word(lang, "followers")} · {number(tg["subscribers"], lang)}'
    card.text(45, 392, f"Telegram · {stats}", 19, limit=435)
    return card


def ratings(data, lang):
    note = f'{word(lang, "ratings")}  ·  {data["ratings"]}'
    card = Card(word(lang, "rating"), rating(data, lang), note, GREEN, "stars")
    for i in range(5):
        x = 89 + i * 114
        card.pen.polygon(star(x, 239, 42), "#203349")
        layer = Image.new("RGBA", (90, 90))
        ImageDraw.Draw(layer).polygon(star(45, 45, 42), GOLD)
        width = round(min(1, max(0, data["stars"] - i)) * 90)
        if width:
            card.image.alpha_composite(layer.crop((0, 0, width, 90)), (x - 45, 194))
    card.text(948, 239, f'{word(lang, "reviews")} · {data["reviews"]}', 26, WHITE, "rm", limit=320)
    entries = [(word(lang, "items"), data["resources"]), ("GitHub", data["stars_github"]),
               ("Modrinth", data["follows"])]
    for i, (name, value) in enumerate(entries):
        x = 45 + i * 315
        if i == 1:
            card.pen.polygon(star(x + 13, 346, 14), GOLD)
        if i == 2:
            card.pen.ellipse((x + 5, 332, x + 20, 346), GREEN)
            card.pen.rounded_rectangle((x, 349, x + 25, 359), 5, GREEN)
        card.text(x + (33 if i else 0), 346, name, 25, limit=175)
        card.text(x + 267, 346, value, 30, WHITE, "rm")
    return card


def dashboard(path, data, history, lang):
    grid([downloads(data, history, lang), recent(data, lang),
          audience(data, lang), ratings(data, lang)], path)
