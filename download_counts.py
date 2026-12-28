from languages import number


PLATFORMS = {
    "modrinth": "Modrinth",
    "ru": "SpigotMC.ru",
    "org": "SpigotMC.org",
    "github": "GitHub",
    "builtbybit": "BuiltByBit",
}
KEYS = tuple(PLATFORMS)


def compare(stats, history, today):
    previous = max((day for day in history if day < today), default=None)
    changes = {}
    if previous:
        for index, key in enumerate(KEYS):
            if key not in stats["downloads"] or key in stats.get("stale", []):
                continue
            if key == "builtbybit" and stats.get("bbb_cached"):
                continue
            value = history[previous][index]
            if value is not None:
                changes[key] = stats["downloads"][key] - value
    stats["download_changes"] = changes
    stats["change_period"] = f"{previous:%d.%m} – {today:%d.%m}" if previous else ""


def ranking(stats):
    counts = stats["downloads"]
    changes = stats.get("download_changes", {})
    keys = sorted(counts, key=counts.get, reverse=True)
    return [(key, PLATFORMS[key], counts[key], changes.get(key)) for key in keys]


def delta_text(change, lang):
    if change is None:
        return "(—)"
    sign = "+" if change >= 0 else "−"
    return f"({sign}{number(abs(change), lang)})"


def breakdown(stats, lang):
    return " · ".join(f"{name} {number(count, lang)} {delta_text(change, lang)}"
                      for _, name, count, change in ranking(stats))
