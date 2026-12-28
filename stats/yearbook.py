from collections import Counter
from datetime import datetime
import re

from . import identity
from .telegram import MSK


def timeline(rows, history, today):
    first = {}
    names = {}
    for item in rows:
        key = identity(item["name"])
        names.setdefault(key, item["name"])
        past = history.get(item["url"], {}).get("records", [])
        for version, stamp in [*past, (item["version"], item["stamp"])]:
            day = datetime.fromtimestamp(stamp, MSK).date()
            if day > today:
                continue
            pair = key, re.sub(r"^v(?=\d)", "", version.strip().casefold())
            first[pair] = min(day, first.get(pair, day))
    return sorted((day, names[key]) for (key, _), day in first.items())


def recap(events, channel, calendar, today):
    years = list(range(2025, today.year + 1))
    first = {}
    for day, project in events:
        first[project] = min(day, first.get(project, day))
    output = {}
    for period in [None, *years]:
        span = [period] if period else years
        selected = [(day, name) for day, name in events if day.year in span]
        projects = Counter(name for day, name in selected)
        leader = projects.most_common(1)
        months = Counter((day.year, day.month) for day, name in selected)
        github = [calendar.get(str(year)) for year in span]
        posts = [channel["years"].get(str(year), {}) for year in span]
        totals = dict(
            through=today.isoformat(),
            releases=[months[year, i] for year in span for i in range(1, 13)],
            projects=len(projects),
            new=sum(first[name].year in span for name in projects),
            days=len({day for day, name in selected}),
            leader=leader[0] if leader else None,
            contributions=[n for row in github for n in row["months"]] if all(github) else [],
            active=sum(row["days"] for row in github) if all(github) else None,
            posts=[n for row in posts for n in row.get("months", [0] * 12)],
            readership=[n for row in posts for n in row.get("readership", [0] * 12)],
            views=sum(row.get("views", 0) for row in posts),
        )
        output[str(period or "all")] = totals
    return output


def measured_changes(report, history):
    for key, row in report.items():
        if key == "all":
            continue
        year = int(key)
        days = sorted(d for d in history if d.year == year)
        if not days:
            continue
        prior = min(days).replace(day=1, month=1)
        before = [d for d in history if (prior - d).days == 1]
        dates = before + days
        if len(dates) > 1:
            start, end = dates[0], dates[-1]
            change = history[end][-1] - history[start][-1]
            for i, initial in enumerate(history[start][:-1]):
                if initial is None:
                    first = next((history[d][i] for d in dates if history[d][i] is not None), 0)
                    change -= first
            row["growth"] = [start.isoformat(), end.isoformat(), change]
