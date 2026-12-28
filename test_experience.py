from datetime import date
from unittest import TestCase

from experience import SKILLS, duration, elapsed, markup, render, replace
from languages import LANGS


class ExperienceTests(TestCase):
    def test_baseline(self):
        actual = {name: n for name, n, _ in SKILLS}
        self.assertEqual(actual, {"Java": 60, "TypeScript": 60, "JavaScript": 60, "Python": 24,
                                  "C#": 7, "Go": 3, "Luau": 3, "Rust": 2, "C++": 2})

    def test_day_28(self):
        self.assertEqual(elapsed(date(2026, 12, 28)), 0)
        self.assertEqual(elapsed(date(2027, 1, 27)), 0)
        self.assertEqual(elapsed(date(2027, 1, 28)), 1)
        self.assertEqual(elapsed(date(2027, 2, 28)), 2)
        self.assertEqual(elapsed(date(2028, 2, 29)), 14)

    def test_duration(self):
        self.assertEqual(duration(2, "ru"), "2 мес.")
        self.assertEqual(duration(12, "ru"), "1 год")
        self.assertEqual(duration(24, "ru"), "2 года")
        self.assertEqual(duration(60, "ru"), "5 лет")
        self.assertEqual(duration(61, "ru"), "5 лет 1 мес.")
        self.assertEqual(duration(13, "zh"), "1年 1个月")
        self.assertEqual(duration(14, "es"), "1 año 2 meses")

    def test_all_languages(self):
        for lang in LANGS:
            source = "intro\n" + markup(lang, 0, "a" * 40) + "\nend"
            updated = replace(source, lang, 1, "b" * 40)
            self.assertEqual(updated, replace(updated, lang, 1, "b" * 40))
            self.assertTrue(updated.startswith("intro\n"))
            self.assertTrue(updated.endswith("\nend"))
            for name, count, _ in SKILLS:
                self.assertIn(f"{name} {duration(count + 1, lang)}", updated)
            for mobile in [False, True]:
                self.assertGreater(render(lang, 11, mobile).width, 900)
        with self.assertRaises(ValueError):
            replace("no tags", "en", 3, "c" * 40)
