from datetime import date, datetime, timezone
from unittest import TestCase

from languages import LANGS
from recap import yearbook
from stats.calendar_data import parse_calendar
from stats.telegram import by_year, posts
from stats.yearbook import measured_changes, recap, timeline


class YearbookTests(TestCase):
    def test_midnight_and_duplicates(self):
        stamp = int(datetime(2025, 12, 31, 20, 59, tzinfo=timezone.utc).timestamp())
        a = dict(name="Test", version="v1", url="a", stamp=stamp)
        b = dict(name="test", version="1", url="b", stamp=stamp + 120)
        events = timeline([a, b, dict(a, version="2", stamp=stamp + 120)], {}, date(2026, 1, 1))
        self.assertEqual(events, [(date(2025, 12, 31), "Test"), (date(2026, 1, 1), "Test")])
        data = recap(events, {"years": {}}, {}, date(2026, 1, 1))
        self.assertEqual(data["all"]["projects"], 1)
        self.assertEqual(data["2026"]["new"], 0)
        self.assertEqual(data["2025"]["releases"][-1], 1)
        self.assertEqual(data["2026"]["releases"][0], 1)

    def test_new_year(self):
        post = ('<div data-post="hplugin/3"><span class="tgme_widget_message_views">1.2K</span>'
                '<time datetime="2026-12-31T21:15:00+00:00"></time></div>')
        channel = dict(years=by_year(dict(posts(post))))
        report = recap([], channel, {}, date(2027, 1, 1))
        self.assertEqual(report["2027"]["views"], 1200)
        self.assertEqual(report["2026"]["views"], 0)
        self.assertEqual(sum(report["all"]["posts"]), 1)
        measured_changes(report, {date(2026, 12, 31): [10], date(2027, 1, 1): [32]})
        self.assertEqual(report["2027"]["growth"][-1], 22)
        self.assertNotIn("growth", report["2025"])
        for lang in LANGS:
            html = yearbook(dict(recap=report, recap_cached=False), "base", lang)
            self.assertEqual(html.count("<details>"), 3)
            self.assertLess(html.index("recap-all.png"), html.index("<details>"))
            self.assertIn("recap-2027.png", html)

    def test_before_new_year(self):
        report = recap([], {"years": {}}, {}, date(2026, 12, 31))
        html = yearbook(dict(recap=report, recap_cached=False), "base", "ru")
        self.assertIn("Сбор начнётся 1 января", html)
        self.assertNotIn("recap-2027.png", html)
        self.assertEqual(html.count("<details>"), 2)

    def test_calendar_requires_full_coverage(self):
        with self.assertRaises(ValueError):
            parse_calendar("0 contributions in 2026", 2026)
