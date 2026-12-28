from datetime import date
import json

from download_counts import delta_text
from languages import number, word


RATE_PERCENT = 3
MODELED = {"modrinth": "Modrinth", "org": "SpigotMC.org", "github": "GitHub"}


def inputs(data):
    current = {"Telegram": data["telegram"]["views"], "SpigotMC.ru": data["view_count"]}
    if "bbb_views" in data:
        current["BuiltByBit"] = data["bbb_views"]
    for key, name in MODELED.items():
        count = data["downloads"][key]
        if key == "modrinth" and key in data.get("stale", []):
            count = data["last_modrinth_downloads"]
        current[name] = count
    return current


def counts(values):
    return {name: round(n * 100 / RATE_PERCENT) if name in MODELED.values() else n
            for name, n in values.items()}


def view_counts(data):
    values = counts(inputs(data))
    measured = {name: values[name] for name in values if name not in MODELED.values()}
    order = sorted(MODELED.values(), key=values.get, reverse=True)
    estimated = {name: values[name] for name in order}
    return measured, estimated


def total_views(data):
    return sum(counts(inputs(data)).values())


def record_views(folder, data, today):
    path = folder / "audience.json"
    history = json.loads(path.read_bytes()) if path.exists() else {}
    current = inputs(data)
    days = sorted(day for day in history if 'T' not in day and day < today.isoformat())
    baseline = days[-1] if days else None
    if not baseline:
        baseline = next((day for day in history if day.startswith(today.isoformat() + "T")), None)
    if baseline:
        old = counts(history[baseline])
        now = counts(current)
        data["view_changes"] = {name: now[name] - old[name] for name in now if name in old}
        if data.get("bbb_cached"):
            data["view_changes"].pop("BuiltByBit", None)
        if "T" in baseline:
            data["view_period"] = f"{today:%d.%m} · {baseline[11:16]}"
        else:
            data["view_period"] = date.fromisoformat(baseline).strftime("%d.%m") + f" – {today:%d.%m}"
    else:
        data["view_changes"] = {}
        data["view_period"] = ""
    if not data.get("stale") and not data["telegram"].get("cached"):
        history[today.isoformat()] = current
        path.write_text(json.dumps(history, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def view_description(data, lang):
    measured, estimated = view_counts(data)
    changes = data.get("view_changes", {})

    def format_part(group):
        return ", ".join(f"{key} {number(n, lang)} {delta_text(changes.get(key), lang)}"
                         for key, n in group.items())

    total = number(total_views(data), lang)
    delta = delta_text(sum(changes.values()) if changes else None, lang)
    return (f'{word(lang, "audience")} {total} {delta} · '
            f'{word(lang, "counters")} · {format_part(measured)} · '
            f'{word(lang, "modeled")} · {format_part(estimated)}')
