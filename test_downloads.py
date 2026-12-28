from datetime import date, timedelta
from unittest import TestCase

from download_counts import breakdown, compare, ranking
from languages import LANGS
from sections import metric_block
from test_profile import snapshot


class DownloadTests(TestCase):
    def setUp(self):
        self.day = date(2026, 12, 28)
        self.stats = snapshot()
        self.stats["downloads"] = dict(ru=105, org=205, github=84, modrinth=192)
        self.history = {self.day - timedelta(days=1): [188, 100, 203, 70, None, 561],
                        self.day: [192, 105, 205, 84, None, 586]}

    def test_repeated_run_and_new_leader(self):
        compare(self.stats, self.history, self.day)
        self.assertEqual(self.stats["download_changes"], dict(org=2, modrinth=4, ru=5, github=14))
        self.stats["downloads"]["github"] = 220
        compare(self.stats, self.history, self.day)
        self.assertEqual(ranking(self.stats)[0], ("github", "GitHub", 220, 150))
        for lang in LANGS:
            alt = breakdown(self.stats, lang)
            self.assertEqual(alt, "GitHub 220 (+150) · SpigotMC.org 205 (+2) · Modrinth 192 (+4) · SpigotMC.ru 105 (+5)")
            html = metric_block(self.stats, lang)
            self.assertIn(alt, html)
            self.assertLess(html.index(">GitHub</a>"), html.index(">SpigotMC.org</a>"))

    def test_stale_and_missing_baseline(self):
        compare(self.stats, {}, self.day)
        self.assertEqual(breakdown(self.stats, "ru").count("(—)"), 4)
        self.stats["stale"] = ["modrinth"]
        self.stats["downloads"].update(ru=100, github=69)
        compare(self.stats, self.history, self.day)
        values = breakdown(self.stats, "ru")
        self.assertIn("Modrinth 192 (—)", values)
        self.assertIn("SpigotMC.ru 100 (+0)", values)
        self.assertIn("GitHub 69 (−1)", values)
