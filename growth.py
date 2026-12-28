from datetime import date, timedelta
from pathlib import Path
import csv


from PIL import Image, ImageDraw, ImageFont
from languages import filename, word


ROOT = Path(__file__).resolve().parent


GOLD = "#FDBE00"
INK = "#10151D"
WHITE = "#F3F6FB"
SOFT = "#AFBBCB"
KEYS = ("modrinth", "ru", "org", "github")


def record(folder, stats, today):
    path = folder / "downloads.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        history = {}
        for row in reader:
            day = date.fromisoformat(row[0])
            nums = list(map(int, row[1:]))
            if len(nums) != 5 or sum(nums[:-1]) != nums[-1] or min(nums) < 0:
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


def chart(path, history, lang):
    day = max(history)
    first = day - timedelta(days=29)
    dates = sorted(d for d in history if first <= d <= day)
    numbers = [history[d][-1] for d in dates]
    change = numbers[-1] - numbers[0]
    image = Image.new("RGB", (1800, 488), INK)
    pen = ImageDraw.Draw(image)

    def text(x, y, value, size, color=WHITE, align="lm", weight="Medium"):
        font = ImageFont.truetype(str(ROOT / "brand" / f"Unbounded-{weight}.ttf"), size * 2)
        pen.text((2 * x, 2 * y), value, font=font, fill=color, anchor=align)

    def fmt(number):
        return f"{number:,}".replace(",", " " if lang in ("ru", "es", "fr") else ",")

    numeric = lang in ("ar", "zh")
    if numeric:
        pen.line([(74, 26), (74, 54)], fill=SOFT, width=4)
        pen.line([(61, 43), (74, 56), (87, 43)], fill=SOFT, width=4)
        pen.line([(54, 57), (54, 66), (94, 66), (94, 57)], fill=SOFT, width=4)
    else:
        text(28, 29, word(lang, "downloads").upper(), 12, SOFT)
    text(26, 73, f"{fmt(numbers[-1])}+", 34, GOLD, weight="Bold")
    difference = ("+" if change >= 0 else "") + fmt(change)
    change_label = difference + " " + word(lang, "delta") if change else word(lang, "flat")
    text(28, 116, difference if numeric else change_label, 13)
    text(28, 144, f"{dates[0]:%d.%m.%Y} — {day:%d.%m.%Y}", 10, SOFT)
    coverage = "" if numeric else word(lang, "tracked")
    text(867, 26, f"{coverage}   {len(dates)} / 30", 10, SOFT, "rm")
    left, right, top, bottom = 315, 865, 53, 136
    pad = max(2, round((max(numbers) - min(numbers)) * .2))
    low, high = min(numbers) - pad, max(numbers) + pad
    for v in [high, (low + high) // 2, low]:
        y = round(bottom - (v - low) / (high - low) * (bottom - top))
        pen.line((left * 2, y * 2, right * 2, y * 2), fill="#303B4A", width=2)
        text(left - 13, y, fmt(v), 10, SOFT, "rm")
    span = max(1, (day - dates[0]).days)
    points = []
    for d, v in zip(dates, numbers):
        x = right - (day - d).days * (right - left) / span
        y = bottom - (v - low) * (bottom - top) / (high - low)
        points.append((round(x * 2), round(y * 2)))
    if len(points) > 1:
        pen.line(points, fill=GOLD, width=5, joint="curve")
    for i, (x, y) in enumerate(points):
        if i in (0, len(points) - 1) or len(points) <= 10:
            pen.ellipse((x - 9, y - 9, x + 9, y + 9), fill=GOLD, outline=INK, width=3)
    for i in sorted(set(round(k * (len(points) - 1) / 4) for k in range(5))):
        x = points[i][0] / 2
        text(x, 155, dates[i].strftime("%d.%m"), 10, SOFT, "mm")
    counts = history[day][:4]
    names = ("Modrinth", "SpigotMC.ru", "SpigotMC.org", "GitHub")
    colors = ("#79E5A0", GOLD, "#FF9866", "#9BBEFF")
    cursor = 55
    for i, (value, label, color) in enumerate(zip(counts, names, colors)):
        length = round(value / sum(counts) * 1690)
        pen.rectangle((cursor, 366, cursor + max(0, length - 5), 374), fill=color)
        cursor += length
        x = 28 + i * 216
        pen.ellipse((2*x, 422, 2*x+14, 436), fill=color)
        text(x + 13, 215, label, 11, SOFT)
        text(x + 190, 215, fmt(value), 13, WHITE, "rm", "Bold")
    image.save(path, optimize=True)


def release_chart(path, activity):
    day = date.fromisoformat(activity["start"])
    days = activity["days"]
    canvas = Image.new("RGB", (1800, 266), INK)
    draw = ImageDraw.Draw(canvas)
    axis = ImageFont.truetype(str(ROOT / "brand" / "Unbounded-Medium.ttf"), 18)
    counts = ImageFont.truetype(str(ROOT / "brand" / "Unbounded-Bold.ttf"), 21)
    for i, count in enumerate(days):
        x = 70 + round(i * 1660 / 29)
        top = 198 - round(140 * count / max(1, max(days)))
        color = GOLD if count else "#3E4B5E"
        draw.rounded_rectangle((x - 17, top, x + 17, 205), radius=4, fill=color)
        if count:
            draw.text((x, top - 24), str(count), font=counts, fill=WHITE, anchor="mm")
        if i in (0, 5, 10, 15, 20, 25, 29):
            stamp = (day + timedelta(days=i)).strftime("%d.%m")
            draw.text((x, 235), stamp, font=axis, fill=SOFT, anchor="mm")
    canvas.save(path, optimize=True)


def build(folder, stats, today=None):
    from annual_chart import charts
    from stats.yearbook import measured_changes

    today = today or date.today()
    history = record(folder, stats, today)
    measured_changes(stats["recap"], history)
    charts(folder, stats["recap"], today)
    for lang in ("en", "ru", "es", "fr", "zh"):
        target = folder / filename(lang)
        if target.is_symlink():
            raise ValueError("Unexpected chart symlink")
        chart(target, history, lang)
    release_chart(folder / "releases.png", stats["activity"])
