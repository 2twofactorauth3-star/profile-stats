from unittest import TestCase

from dashboard import audience
from languages import LANGS, number
from view_totals import total_views, view_counts, view_description


class ViewTests(TestCase):
    def setUp(self):
        self.data = dict(telegram=dict(views=354599, subscribers=3870, posts=296),
                         view_count=119913, viewed=61, stale=[],
                         downloads=dict(ru=3867, org=6462, github=925, modrinth=4703))

    def test_counts_only_missing_platforms_at_seven_and_a_half_percent(self):
        measured, estimated = view_counts(self.data)
        self.assertEqual(measured, {"Telegram": 354599, "SpigotMC.ru": 119913})
        self.assertEqual(estimated, {"Modrinth": 62707, "SpigotMC.org": 86160, "GitHub": 12333})
        self.assertEqual(total_views(self.data), 635712)
        self.data["downloads"]["ru"] += 300
        self.assertEqual(total_views(self.data), 635712)
        self.data["downloads"]["github"] += 1
        self.assertEqual(total_views(self.data), 635726)

    def test_last_known_value_instead_of_placeholder(self):
        self.data.update(stale=["modrinth"], last_modrinth_downloads=4703)
        self.data["downloads"]["modrinth"] = 4500
        self.assertEqual(total_views(self.data), 635712)

    def test_all_languages(self):
        for lang in LANGS:
            text = view_description(self.data, lang)
            self.assertIn("7,5%" if lang in ("ru", "es", "fr") else "7.5%", text)
            self.assertIn("≈" + number(635712, lang), text)
            self.assertEqual(audience(self.data, lang).image.size, (1000, 420))
