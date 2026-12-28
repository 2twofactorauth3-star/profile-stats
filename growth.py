from datetime import date
import csv

from annual_chart import annual_chart
from dashboard import dashboard
from download_counts import KEYS, compare
from languages import LANGS
from stats.yearbook import measured_changes
from view_totals import record_views


def record(folder, stats, today):
    path = folder / "downloads.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        history = {}
        for row in reader:
            day = date.fromisoformat(row[0])
            nums = [int(x) if x else None for x in row[1:]]
            known = [n for n in nums[:-1] if n is not None]
            if len(nums) != len(KEYS) + 1 or sum(known) != nums[-1] or min(known) < 0:
                raise ValueError("Invalid daily measurement")
            history[day] = nums
    if not stats["stale"]:
        values = [stats["downloads"][key] for key in KEYS]
        history[today] = values + [sum(values)]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(header)
            for day in sorted(history):
                writer.writerow([day, *history[day]])
    return history


def names(stats):
    for lang in LANGS:
        yield f"overview-{lang}.png"
        for key in stats["recap"]:
            yield f"recap-{key}-{lang}.png"


def build(folder, stats, today=None):
    today = today or date.today()
    history = record(folder, stats, today)
    record_views(folder, stats, today)
    compare(stats, history, today)
    measured_changes(stats["recap"], history)
    for lang in LANGS:
        dashboard(folder / f"overview-{lang}.png", stats, history, lang)
        for key, row in stats["recap"].items():
            annual_chart(folder / f"recap-{key}-{lang}.png", key, row, lang)
