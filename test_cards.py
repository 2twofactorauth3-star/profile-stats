from datetime import date, timedelta
from unittest import TestCase

from cards import curve
from dashboard import downloads
from languages import LANGS


class CardTests(TestCase):
    def test_curves_stay_within_measurements(self):
        points = [(0, 100), (50, 5), (115, 5), (175, 100), (200, 80)]
        path = curve(points)
        for x, y in points:
            self.assertEqual(path[x], (x, y))
        for (x, a), (end, b) in zip(points, points[1:]):
            for _, value in path[x:end]:
                self.assertTrue(min(a, b) <= value <= max(a, b))

    def test_distribution_and_growth(self):
        data = {"downloads": {"ru": 5000, "org": 12000, "modrinth": 5000, "github": 3200}}
        history = {}
        for i in range(3):
            history[date(2026, 12, 27) + timedelta(days=i)] = [25200 + i]
            for lang in LANGS:
                card = downloads(data, history, lang)
                self.assertEqual(card.image.size, (1000, 420))
