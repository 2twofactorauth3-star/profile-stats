from unittest import TestCase
from unittest.mock import patch

from annual_chart import annual_chart
from cards import Card
from dashboard import audience
from languages import LANGS, number
from test_profile import snapshot
from view_totals import total_views, view_counts, view_description


class ViewTests(TestCase):
    def setUp(self):
        self.data = dict(telegram=dict(views=354599, subscribers=3870, posts=296),
                         view_count=119913, viewed=61, stale=[],
                         downloads=dict(ru=3867, org=6462, github=925, modrinth=4703))

    def test_counts_only_missing_platforms_at_three_percent(self):
        measured, estimated = view_counts(self.data)
        self.assertEqual(measured, {"Telegram": 354599, "SpigotMC.ru": 119913})
        self.assertEqual(estimated, {"Modrinth": 156767, "SpigotMC.org": 215400, "GitHub": 30833})
        self.assertEqual(total_views(self.data), 877512)
        self.data["downloads"]["ru"] += 300
        self.assertEqual(total_views(self.data), 877512)
        self.data["downloads"]["github"] += 1
        self.assertEqual(total_views(self.data), 877546)

    def test_last_known_value_instead_of_placeholder(self):
        self.data.update(stale=["modrinth"], last_modrinth_downloads=4703)
        self.data["downloads"]["modrinth"] = 4500
        self.assertEqual(total_views(self.data), 877512)

    def test_all_languages(self):
        for lang in LANGS:
            text = view_description(self.data, lang)
            self.assertNotIn("%", text)
            self.assertNotIn("\u2248", text)
            self.assertIn(number(877512, lang), text)
            self.assertEqual(audience(self.data, lang).image.size, (1000, 420))

    def test_view_labels_on_overview_and_recap(self):
        draw = Card.text
        row = snapshot()["recap"]["all"]

        def checked(card, x, y, label, *args, **kwargs):
            self.assertNotIn("\u2248", str(label))
            return draw(card, x, y, label, *args, **kwargs)

        with patch.object(Card, "text", checked), patch("annual_chart.grid"):
            for lang in LANGS:
                audience(self.data, lang)
                annual_chart(None, "all", row, lang)
