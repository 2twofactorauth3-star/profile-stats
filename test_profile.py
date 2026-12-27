from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from growth import record
from sections import metric_block, refresh
from spigot import ORG, parse_page
from stats import ROOT, SOURCES, latest, summarize
from stats.ratings import newest, parse_ratings
import json


def snapshot():
    data = {key: json.loads((ROOT / f"{key}.json").read_bytes()) for key in SOURCES}
    ratings = json.loads((ROOT / "latest.json").read_bytes())
    with patch("stats.update_cache", return_value=(12, 0, ratings)):
        return summarize(data, "test", [])


class ProfileTests(TestCase):
    def test_incomplete_page(self):
        with self.assertRaises(ValueError):
            parse_page(ORG, "<html>unavailable</html>", 1)

    def test_version_identity(self):
        release = dict(name="hClans", version="v1", source="Modrinth", stamp=600, url="https://modrinth.com/")
        releases = [release, dict(release, version="1", stamp=610), dict(release, version="2", stamp=620)]
        releases.extend(dict(release, name=f"Project{i}", stamp=i) for i in range(6))
        releases.append(dict(release, name="H-CLANS", stamp=590))
        result = latest(releases)
        self.assertEqual([r["name"] for r in result], ["hClans", "Project5", "Project4", "Project3", "Project2"])
        self.assertEqual(result[0]["version"], "2")

    def test_rounding(self):
        for value, expected in [(4.88, "4.9"), (4.849, "4.8"), (4.85, "4.9"), (5, "5.0")]:
            data = dict(snapshot(), stars=value)
            self.assertIn(expected + "/5", metric_block(data, False))
            self.assertIn(expected.replace(".", ",") + "/5", metric_block(data, True))

    def test_recent_ratings(self):
        data = snapshot()["recent"]
        rows = newest([*reversed(data), data[0]])
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["stamp"], max(row["stamp"] for row in data))
        html = ('<li id="review-234-7" data-author="player">'
                '<span class="ratings" title="5.0"></span><span class="DateTime" title="Oct 28, 2026 at 12:26 PM">')
        plugin = dict(source="SpigotMC.org", url="https://www.spigotmc.org/resources/test.1/", name="Test")
        self.assertEqual(parse_ratings(html, plugin)[0]["stars"], 5)
        html = ('<span id="resource-review-123"></span><meta itemprop="name" content="User">'
                '<span class="ratingStars" title="4.00 звёзд"></span><time data-time="1792840990">')
        plugin.update(source="SpigotMC.ru", url="https://spigotmc.ru/resources/test.1/")
        self.assertTrue(parse_ratings(html, plugin)[0]["url"].endswith("#resource-review-123"))

    def test_profile_sections(self):
        data = snapshot()
        self.assertGreaterEqual(data["resources"], 1)
        self.assertEqual(len({entry["name"] for entry in data["releases"]}), 5)
        for ru in (True, False):
            source = "intro\n<!-- metrics --><!-- /metrics -->\n<!-- releases --><!-- /releases -->"
            source += "\n<!-- graph --><!-- /graph -->\nend"
            updated = refresh(source, data, "1" * 40, ru)
            self.assertEqual(updated.count("⭐"), 4)
            self.assertTrue(updated.startswith("intro\n"))
            self.assertTrue(updated.endswith("\nend"))
            self.assertEqual(updated, refresh(updated, data, "1" * 40, ru))
            with self.assertRaises(ValueError):
                refresh("missing sections", data, "1" * 40, ru)

    def test_daily_history(self):
        data = snapshot()
        today = date.today()
        with TemporaryDirectory() as root:
            folder = Path(root)
            path = folder / "downloads.csv"
            path.write_text("date,modrinth,spigotmc_ru,spigotmc_org,github,total\n")
            record(folder, data, today)
            history = record(folder, data, today)
            self.assertEqual(list(history), [today])
            before = path.read_bytes()
            record(folder, dict(data, stale=["ru"]), today + timedelta(days=1))
            self.assertEqual(before, path.read_bytes())
            self.assertEqual(history[today][-1], sum(data["downloads"].values()))
