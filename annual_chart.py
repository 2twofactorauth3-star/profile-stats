from datetime import date

from cards import Card, PINK, GREEN, GOLD, BLUE, grid
from languages import number, word


def monthly(row, key, lang, name, title, note, color, icon, prefix=""):
    series = row[name]
    total = prefix + number(sum(series), lang) if series else "—"
    card = Card(word(lang, title), total, note, color, icon)
    if not series:
        return card
    today = date.fromisoformat(row["through"])
    year = 2025 if key == "all" else int(key)
    active = series[:(today.year - year) * 12 + today.month]
    if len(active) <= 12 and key != "all":
        labels = [f"{i + 1:02}" for i in range(len(active))]
    else:
        labels = [f"{i % 12 + 1:02}.{year + i // 12 - 2000:02}" for i in range(len(active))]
    ticks = sorted({round(k * (len(active) - 1) / 4) for k in range(5)})
    card.plot(active, [(i, labels[i]) for i in ticks])
    return card


def annual_chart(path, key, row, lang):
    def note(label, value):
        return f'{word(lang, label)}  ·  {number(value, lang)}'

    releases = monthly(row, key, lang, "releases", "versions", note("projects", row["projects"]),
                       PINK, "pulse")
    days = note("days", row["active"]) if row["active"] is not None else ""
    contributions = monthly(row, key, lang, "contributions", "contributions", days, BLUE, "code")
    count = sum(row["posts"])
    average = note("avg", round(row["views"] / count)) if count else ""
    views = monthly(row, key, lang, "readership", "readership", average, GREEN, "views", "≈")
    months = row["posts"]
    when = months.index(max(months))
    first = 2025 if key == "all" else int(key)
    peak = f'{word(lang, "high")}  ·  {when % 12 + 1:02}.{first + when // 12}  ·  {max(months)}'
    posts = monthly(row, key, lang, "posts", "post_count", peak if count else "", GOLD, "plane")
    footer = [note("active", row["days"])]
    if row["leader"]:
        name, count = row["leader"]
        footer.append(f'{word(lang, "leader")} · {name[:25]} · {count}')
    if key != "all":
        footer.append(note("new", row["new"]))
    if row.get("growth"):
        start, end, increase = row["growth"]
        dates = "–".join(date.fromisoformat(d).strftime("%d.%m") for d in (start, end))
        footer.append(f'{word(lang, "growth")} {increase:+d} · {dates}')
    grid([releases, contributions, posts, views], path, footer)
