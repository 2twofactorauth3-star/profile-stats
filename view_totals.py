from languages import number, word


RATE_PERCENT = 2.5
MODELED = {"modrinth": "Modrinth", "org": "SpigotMC.org", "github": "GitHub"}


def rate_label(lang):
    value = str(RATE_PERCENT)
    if lang in ("ru", "es", "fr"):
        value = value.replace(".", ",")
    return value + "%"


def view_counts(data):
    measured = {"Telegram": data["telegram"]["views"], "SpigotMC.ru": data["view_count"]}
    estimated = {}
    for key, name in MODELED.items():
        count = data["downloads"][key]
        if key == "modrinth" and key in data.get("stale", []):
            count = data["last_modrinth_downloads"]
        estimated[name] = round(count * 100 / RATE_PERCENT)
    return measured, estimated


def total_views(data):
    measured, estimated = view_counts(data)
    return sum(measured.values()) + sum(estimated.values())


def view_description(data, lang):
    measured, estimated = view_counts(data)
    total = number(total_views(data), lang)
    counters = ", ".join(f"{key} {number(n, lang)}" for key, n in measured.items())
    estimates = ", ".join(f"{key} ≈{number(n, lang)}" for key, n in estimated.items())
    return (f'{word(lang, "audience")} ≈{total} · {word(lang, "counters")} · {counters} · '
            f'{word(lang, "modeled")} {rate_label(lang)} · {estimates}')
