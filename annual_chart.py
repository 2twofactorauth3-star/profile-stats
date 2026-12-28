from PIL import Image, ImageDraw, ImageFont

from growth import ROOT, GOLD, INK, SOFT, WHITE


def annual_chart(path, key, report, today):
    image = Image.new("RGB", (1800, 360), INK)
    pen = ImageDraw.Draw(image)
    regular = ImageFont.truetype(str(ROOT / "brand" / "Unbounded-Medium.ttf"), 21)
    bold = ImageFont.truetype(str(ROOT / "brand" / "Unbounded-Bold.ttf"), 25)
    series = [report[name] for name in ("releases", "posts", "contributions")]
    span = len(series[0])
    start = int(key) if key != "all" else 2025
    elapsed = (today.year - start) * 12 + today.month
    peak = max(1, max(value for row in series for value in row))
    scale = ((peak + 3) // 4) * 4
    for tick in range(5):
        y = 284 - tick * 54
        pen.line((102, y, 1760, y), fill="#2B3543", width=2)
        pen.text((80, y), str(tick * scale // 4), font=regular, fill=SOFT, anchor="rm")
    step = 1656 / span
    width = max(2, round(step * .20))
    for month in range(span):
        x = round(104 + step * (month + .5))
        if month % 12 == 0:
            pen.text((round(x + 5.5 * step), 30), str(start + month // 12), font=bold, fill=WHITE, anchor="mm")
            if month:
                split = round(x - step / 2)
                pen.line((split, 14, split, 340), fill="#4B586B", width=2)
        if span <= 24 or month % (2 if span <= 48 else 3) == 0:
            pen.text((x, 321), f"{month % 12 + 1:02}", font=regular,
                     fill=SOFT if month < elapsed else "#546072", anchor="mm")
        for i, (row, color) in enumerate(zip(series, [GOLD, "#79E5A0", "#9BBEFF"])):
            if not row or not row[month]:
                continue
            left = x + (i - 1) * (width + 3) - width // 2
            y = 284 - max(3, round(216 * row[month] / scale))
            pen.rounded_rectangle((left, y, left + width, 284), radius=min(4, width // 3), fill=color)
    image.save(path, optimize=True)


def charts(folder, report, today):
    for key, row in report.items():
        annual_chart(folder / f"recap-{key}.png", key, row, today)
