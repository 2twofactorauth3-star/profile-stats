from datetime import date
from html import escape

from languages import display_date, number, word


def summary(key, stats, base, lang):
    direction = ' dir="rtl"' if lang == "ar" else ""

    def metric(name, value, prefix=""):
        count = "—" if value is None else prefix + number(value, lang)
        return f'{word(lang, name)} <strong dir="ltr">{count}</strong>'

    legend = " · ".join([
        "🟨 " + metric("versions", sum(stats["releases"])),
        "🟩 " + metric("post_count", sum(stats["posts"])),
        "🟦 " + metric("contributions", sum(stats["contributions"]) if stats["contributions"] else None),
    ])
    stats_line = [metric("projects", stats["projects"]), metric("active", stats["days"])]
    if key != "all":
        stats_line.insert(1, metric("new", stats["new"]))
    stats_line.append(metric("gitdays", stats["active"]))
    highlights = [metric("post_views", stats["views"], "≈")]
    if stats["leader"]:
        project, count = stats["leader"]
        label = f'<strong dir="ltr">{escape(project)} · {count}</strong>'
        highlights.append(f'{word(lang, "leader")} {label}')
    period = key if key != "all" else word(lang, "all")
    lines = [
        f'<p align="center"{direction}>{legend}</p>',
        f'<img src="{base}/recap-{key}.png" width="100%" alt="{word(lang, "chart_month")} · {period}" />',
        f'<p align="center"{direction}>{" · ".join(stats_line)}<br />',
        " · ".join(highlights),
    ]
    if stats.get("growth"):
        start, end, increase = stats["growth"]
        dates = " – ".join(display_date(date.fromisoformat(d), lang) for d in (start, end))
        delta = metric("delta_year", increase, "+" if increase >= 0 else "")
        lines.append(f'<br /><sub>{delta} · <span dir="ltr">{dates}</span></sub>')
    lines.append("</p>")
    return "\n".join(lines)


def yearbook(data, base, lang):
    years = data["recap"]
    direction = ' dir="rtl"' if lang == "ar" else ""
    title = f'{word(lang, "recap")} · {word(lang, "all")}'
    blocks = [f'<h3{direction}>{title}</h3>', summary("all", years["all"], base, lang)]
    for key in sorted(years.keys() - {"all"}, reverse=True):
        row = years[key]
        hint = f'{word(lang, "versions")} {number(sum(row["releases"]), lang)}'
        hint += f' · {word(lang, "projects")} {row["projects"]}'
        body = summary(key, row, base, lang)
        blocks.append(f'<details><summary{direction}><strong>{key}</strong> · {hint}</summary>\n'
                      f'{body}\n</details>')
    if "2027" not in years:
        blocks.append(f'<p{direction}><sub><strong>2027</strong> · {word(lang, "future")}</sub></p>')
    if data["recap_cached"]:
        blocks.append(f'<p{direction}><sub>{word(lang, "stale")}</sub></p>')
    return "\n\n".join(blocks)
