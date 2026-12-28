from html import escape

from languages import number, word


def summary(key, stats, base, lang):
    values = (("versions", sum(stats["releases"])), ("projects", stats["projects"]),
              ("post_count", sum(stats["posts"])), ("readership", stats["views"]))
    alt = " · ".join(f"{word(lang, label)} {number(value, lang)}" for label, value in values)
    return f'<img src="{base}/recap-{key}-{lang}.png" width="100%" alt="{escape(alt)}" />'


def yearbook(data, base, lang):
    years = data["recap"]
    direction = ' dir="rtl"' if lang == "ar" else ""
    title = word(lang, "all")
    blocks = [f'<h3{direction}>{title}</h3>', summary("all", years["all"], base, lang)]
    for key in sorted(years.keys() - {"all"}, reverse=True):
        body = summary(key, years[key], base, lang)
        blocks.append(f'<details><summary{direction}><strong>{key}</strong></summary>\n'
                      f'{body}\n</details>')
    if data["recap_cached"]:
        blocks.append(f'<sub>{word(lang, "stale")}</sub>')
    return "\n\n".join(blocks)
