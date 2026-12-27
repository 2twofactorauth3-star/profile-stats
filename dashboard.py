from urllib.parse import quote_plus

from languages import number, word


def dashboard(data, base, lang):
    def title(key):
        return word(lang, key)

    def value(key, count, approximate=False):
        prefix = "≈" if approximate else ""
        return f'{title(key)} <strong dir="ltr">{prefix}{number(count, lang)}</strong>'

    stats = data["activity"]
    days = stats["days"]
    total = number(sum(days), lang)
    if stats["partial"]:
        total += "+"
    period = " · ".join([
        f'{title("versions")} <strong dir="ltr">{total}</strong>',
        value("projects", stats["projects"]),
        value("active", sum(n > 0 for n in days)),
    ])
    tg = data["telegram"]
    combined = number(data["view_count"] + tg["views"], lang)
    channel = number(tg["views"], lang)
    resources = number(data["view_count"], lang)
    peak = f'<a href="https://t.me/hplugin/{tg["peak"]}">{title("top")}</a>'
    peak += f' <strong dir="ltr">≈{number(tg["peak_views"], lang)}</strong>'
    counter = "https://komarev.com/ghpvc/?username=2twofactorauth3-star"
    counter += f'&amp;label={quote_plus(title("profile"))}&amp;color=885100&amp;style=flat-square'
    note = title("details")
    if tg.get("cached"):
        note += " · Telegram — " + title("stale")
    direction = ' dir="rtl"' if lang == "ar" else ""
    return f'''<h3{direction}>{title("activity")}</h3>

<p align="center"{direction}>{period}</p>
<img src="{base}/releases.png" width="100%" alt="{title("activity")}" />

<h3{direction}>{title("views")} · <strong dir="ltr">≈{combined}</strong></h3>

<table>
  <tr>
    <td width="50%" valign="top"{direction}>
      <strong><a href="https://t.me/hplugin">Telegram · hPlugin</a></strong> · <strong dir="ltr">≈{channel}</strong><br />
      {value("posts", tg["posts"])} · {value("followers", tg["subscribers"], True)}<br />
      {value("average", round(tg["views"] / tg["posts"]), True)}<br />
      {peak}
    </td>
    <td width="50%" valign="top"{direction}>
      <strong><a href="https://spigotmc.ru/resources/authors/he3haukax.64362/">SpigotMC.ru</a></strong> · <strong dir="ltr">{resources}</strong><br />
      {value("pages", data["viewed"])}<br />
      GitHub · {value("stars", data["stars_github"])}<br />
      Modrinth · {value("links", data["follows"])}
    </td>
  </tr>
</table>

<p{direction}><sub>{note}</sub></p>

<p align="center"><img src="{counter}" alt="{title("profile")}" /></p>'''
