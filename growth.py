from datetime import date, timedelta
from pathlib import Path
import csv


from PIL import Image, ImageDraw, ImageFont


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


def chart(path, history, ru):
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
        return f"{number:,}".replace(",", " " if ru else ",")

    text(28, 29, "СКАЧИВАНИЯ" if ru else "DOWNLOADS", 12, SOFT)
    text(26, 73, f"{fmt(numbers[-1])}+", 34, GOLD, weight="Bold")
    difference = f"{change:+,}".replace(",", " " if ru else ",") if change else "0"
    if not change:
        text(28, 116, "Без изменений" if ru else "No change", 13)
    else:
        text(28, 116, difference + (" за период" if ru else " since start"), 13)
    text(28, 144, f"{dates[0]:%d.%m.%Y} — {day:%d.%m.%Y}", 10, SOFT)
    coverage = "ДНЕЙ С ДАННЫМИ" if ru else "DAYS TRACKED"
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
        text(x + 190, 215, fmt(value) + ("+" if i == 1 else ""), 13, WHITE, "rm", "Bold")
    image.save(path, optimize=True)


def build(folder, stats, today=None):
    history = record(folder, stats, today or date.today())
    for name in ("downloads", "downloads-ru"):
        target = folder / f"{name}.png"
        if target.is_symlink():
            raise ValueError("Unexpected chart symlink")
        chart(target, history, name.endswith("ru"))
