from functools import lru_cache
from pathlib import Path
import math
import re

from PIL import Image, ImageColor, ImageDraw, ImageFont


BRAND = Path(__file__).resolve().parent / "brand"
BG, EDGE, WHITE, MUTED = "#050b16", "#1a3144", "#f7faff", "#94abba"
GOLD, PINK, BLUE, GREEN = "#FDBE00", "#ff96ac", "#8dccf2", "#75dfb6"
WIDTH, HEIGHT, GAP = 1000, 420, 22


@lru_cache(maxsize=96)
def font(name, size):
    return ImageFont.truetype(str(BRAND / (name + ".ttf")), size)


def curve(points):
    if len(points) < 2:
        return points
    gaps = [b[0] - a[0] for a, b in zip(points, points[1:])]
    slopes = [(b[1] - a[1]) / gap for a, b, gap in zip(points, points[1:], gaps)]
    tangent = [slopes[0]]
    for a, b in zip(slopes, slopes[1:]):
        tangent.append(2 * a * b / (a + b) if a * b > 0 else 0)
    tangent.append(slopes[-1])
    path = []
    for i, gap in enumerate(gaps):
        x, y = points[i]
        change = points[i + 1][1] - y
        for offset in range(gap):
            u = offset / gap
            v = y + u * u * (3 - 2 * u) * change
            v += gap * u * (1 - u) * ((1 - u) * tangent[i] - u * tangent[i + 1])
            path.append((x + offset, round(v)))
    return path + [points[-1]]


class Card:
    def __init__(self, title, value, note, color, icon):
        self.color = color
        self.image = Image.new("RGBA", (WIDTH, HEIGHT))
        self.pen = ImageDraw.Draw(self.image)
        self.pen.rounded_rectangle((1, 1, WIDTH - 2, HEIGHT - 2), 42, BG, EDGE, 3)
        self.pen.ellipse((41, 52, 55, 66), fill=color)
        self.text(73, 59, title, 32, "#dce8f1", bold=True, limit=775)
        length = self.text(38, 133, value, 62, WHITE, limit=440)
        self.text(64 + length, 144, note, 24, limit=785 - length)
        self.pen.rounded_rectangle((882, 40, 956, 114), 22, "#0b1421", EDGE, 2)
        self.icon(icon)

    def text(self, x, y, label, size, color=MUTED, anchor="lm", bold=False, limit=900):
        label = str(label).replace("\u202f", " ")
        face = "Unbounded-Bold" if bold else "Unbounded-Medium"
        if re.search("[\u0600-\u06ff]", label):
            face = "NotoSansArabic"
            size += 4
        if re.search("[\u4e00-\u9fff]", label):
            face = "NotoSansSC"
            size += 3
        while font(face, size).getlength(label) > limit and size > 16:
            size -= 1
        style = font(face, size)
        if style.getlength(label) > limit:
            raise ValueError(f"Label exceeds card width: {label}")
        self.pen.text((x, y), label, font=style, fill=color, anchor=anchor)
        return round(style.getlength(label))

    def icon(self, key):
        draw = self.pen
        color = self.color

        def line(*points):
            draw.line([(919 + x, 77 + y) for x, y in points], color, 4, joint="curve")

        if key == "download":
            line((0, -18), (0, 7))
            line((-11, -4), (0, 7), (11, -4))
            line((-17, 7), (-17, 16), (17, 16), (17, 7))
        elif key == "pulse":
            line((-21, 1), (-11, 1), (-5, -16), (5, 16), (11, 1), (21, 1))
        elif key == "views":
            line(*[(x, round(-13 * math.cos(x * math.pi / 42))) for x in range(-21, 22)])
            line(*[(x, round(13 * math.cos(x * math.pi / 42))) for x in range(-21, 22)])
            draw.ellipse((913, 71, 925, 83), fill=color)
        elif key == "code":
            line((-10, -11), (-21, 0), (-10, 11))
            line((10, -11), (21, 0), (10, 11))
            line((5, -17), (-5, 17))
        elif key == "plane":
            line((-20, 0), (19, -17), (12, 17), (-4, 6), (19, -17))
            line((-20, 0), (-4, 6))
        else:
            line(*star(0, 0, 20))

    def plot(self, series, ticks, positions=None, bottom=337):
        low, high = min(series), max(series)
        if positions is None:
            positions = [i / max(1, len(series) - 1) for i in range(len(series))]
        height = bottom - 206
        points = []
        for x, value in zip(positions, series):
            fraction = (value - low) / (high - low) if high > low else (0.5 if high else 0)
            points.append((52 + round(896 * x), bottom - round(height * fraction)))
        path = curve(points)
        if len(points) > 1:
            layer = Image.new("RGBA", self.image.size)
            pen = ImageDraw.Draw(layer)
            rgb = ImageColor.getrgb(self.color)
            for x, y in path:
                pen.line((x, y, x, bottom + 15), (*rgb, 255))
            alpha = Image.new("L", (1, HEIGHT))
            alpha.putdata([round(79 * min(1, max(0, (bottom + 15 - y) / (height + 19))) ** 1.4) for y in range(HEIGHT)])
            self.image.paste(layer, (0, 0), Image.composite(alpha.resize(self.image.size),
                             Image.new("L", self.image.size), layer.getchannel("A")))
            self.pen.line(path, self.color, 5, joint="curve")
        if high and (len(points) < 5 or low != high):
            x, y = points[series.index(high)]
            self.pen.ellipse((x - 9, y - 9, x + 9, y + 9), self.color, BG, 3)
        for i, label in ticks:
            x = points[i][0]
            align = "lm" if x < 110 else "rm" if x > 890 else "mm"
            self.text(x, 376, label, 22, anchor=align)


def star(x, y, size):
    return [(x + round(size * (0.5 if i % 2 else 1) * math.sin(math.pi*i/5)),
             y - round(size * (0.5 if i % 2 else 1) * math.cos(math.pi*i/5))) for i in range(11)]


def grid(cards, path, footer=None):
    image = Image.new("RGBA", (WIDTH * 2 + GAP, HEIGHT * 2 + GAP + (110 if footer else 0)))
    for index, card in enumerate(cards):
        image.paste(card.image, ((index % 2) * (WIDTH + GAP), (index // 2) * (HEIGHT + GAP)))
    if footer:
        bar = cards[0]
        bar.image = image
        bar.pen = ImageDraw.Draw(image)
        bar.pen.rounded_rectangle((1, 883, image.width - 2, 970), 32, BG, EDGE, 3)
        column = (image.width - 40) / len(footer)
        for i, caption in enumerate(footer):
            bar.text(20 + (i + .5) * column, 926, caption, 26, anchor="mm", limit=column-44)
            if i:
                x = round(20 + i * column)
                bar.pen.line((x, 908, x, 946), EDGE, 3)
    image.save(path)
