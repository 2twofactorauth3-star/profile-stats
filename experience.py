from datetime import date, datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo
import re
import sys

from PIL import Image, ImageDraw

from cards import BG, EDGE, WHITE, font
from languages import FILES, LANGS

BASE = date(2026, 12, 28)
SKILLS = (
    ("Java", 60, "#ff9457"), ("TypeScript", 60, "#6ab3ff"), ("JavaScript", 60, "#f7de58"),
    ("Python", 24, "#79c6f7"), ("C#", 7, "#c084fc"), ("Go", 3, "#38d2e7"),
    ("Luau", 3, "#6b9bff"), ("Rust", 2, "#f69879"), ("C++", 2, "#9abfff"),
)
ROOT = Path(__file__).resolve().parent
RAW = "https://raw.githubusercontent.com/hPlugin/profile-stats"


def elapsed(day):
    delta = (day.year - BASE.year) * 12 + day.month - BASE.month
    return max(0, delta - (day.day < BASE.day))


def unit(count, years, lang):
    if lang == "zh":
        return f"{count}年" if years else f"{count}个月"
    if lang == "ar":
        if count == 1:
            return "سنة" if years else "شهر"
        if count == 2:
            return "سنتان" if years else "شهران"
        plural = 3 <= count % 100 <= 10
        term = ("سنوات" if plural else "سنة") if years else ("أشهر" if plural else "شهرا")
        return f"{count} {term}"
    if lang == "ru":
        term = "мес."
        if years:
            digit = count % 10 if not 11 <= count % 100 <= 14 else 0
            term = "год" if digit == 1 else "года" if 2 <= digit <= 4 else "лет"
        return f"{count} {term}"
    terms = {"en": ("yr", "mo"), "es": ("año", "mes"), "fr": ("an", "mois")}
    term = terms[lang][0 if years else 1]
    if count > 1 and (years or lang == "es"):
        term += "es" if term == "mes" else "s"
    return f"{count} {term}"


def duration(months, lang):
    years, rest = divmod(months, 12)
    return " ".join(unit(count, kind, lang) for count, kind in [(years, True), (rest, False)] if count)


def filename(lang, mobile):
    suffix = "-mobile" if mobile else ""
    return f"experience-{lang}{suffix}.png"


def render(lang, offset, mobile):
    columns = 1 if mobile else 3
    width, gap = (990, 58) if mobile else (2070, 62)
    row = 120 if mobile else 118
    height = row * (len(SKILLS) // columns) + 32
    image = Image.new("RGBA", (width, height))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((1, 1, width - 2, height - 2), 42, BG, EDGE, 3)
    span = (width - (columns + 1) * gap) // columns
    longest = max(base for _, base, _ in SKILLS) + offset
    face = {"zh": "NotoSansSC", "ar": "NotoSansArabic"}.get(lang, "Unbounded-Medium")
    for i, (name, initial, color) in enumerate(SKILLS):
        months = initial + offset
        value = duration(months, lang)
        x = gap + (i % columns) * (span + gap)
        y = 16 + (i // columns) * row
        label = font("Unbounded-Medium", 41 if mobile else 35)
        pen.text((x, y + 39), name, WHITE, font=label, anchor="lm")
        size = (37 if mobile else 31) + (4 if lang in ("ar", "zh") else 0)
        while font(face, size).getlength(value) + label.getlength(name) > span - 25:
            size -= 1
        pen.text((x + span, y + 39), value, "#c0ccda", font=font(face, size), anchor="rm")
        pen.rounded_rectangle((x, y + 78, x + span, y + 87), 5, "#233041")
        end = x + round(span * months / longest)
        pen.rounded_rectangle((x, y + 78, end, y + 87), 5, color)
    return image


def markup(lang, offset, revision):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Invalid asset revision")
    base = f"{RAW}/{revision}/data"
    alt = " · ".join(f"{name} {duration(n + offset, lang)}" for name, n, _ in SKILLS)
    return f'''<!-- experience -->
<picture>
  <source media="(max-width: 640px)" srcset="{base}/{filename(lang, True)}" />
  <img src="{base}/{filename(lang, False)}" width="100%" alt="{escape(alt)}" />
</picture>
<!-- /experience -->'''


def replace(text, lang, offset, revision):
    pattern = r"<!-- experience -->.*?<!-- /experience -->"
    result, count = re.subn(pattern, lambda _: markup(lang, offset, revision), text, flags=re.S)
    if count != 1:
        raise ValueError("Expected one experience section")
    return result


def generate(offset):
    for lang in LANGS:
        for mobile in (False, True):
            path = ROOT / "data" / filename(lang, mobile)
            render(lang, offset, mobile).save(path)


def publish(offset, revision):
    from update import verify_chart
    from concurrent.futures import ThreadPoolExecutor

    assets = [filename(lang, mobile) for lang in LANGS for mobile in (False, True)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda name: verify_chart(revision, name), assets))
    changes = {}
    for filename_md, lang in FILES.items():
        path = ROOT / "profile" / filename_md
        if path.is_symlink() or not path.is_file():
            raise ValueError("Invalid profile file")
        changes[path] = replace(path.read_text(encoding="utf-8"), lang, offset, revision)
    for path, text in changes.items():
        path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    offset = elapsed(datetime.now(ZoneInfo("Europe/Moscow")).date())
    print("Months since baseline", offset)
    if sys.argv[1:] == ["generate"]:
        generate(offset)
    elif len(sys.argv) == 3 and sys.argv[1] == "publish":
        publish(offset, sys.argv[2])
    else:
        raise SystemExit("Use generate or publish <revision>")
