from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from growth import record
from sections import refresh
from spigot import ORG, parse_page
from stats import ROOT, SOURCES, latest, summarize
import json


def snapshot():
    data = {key: json.loads((ROOT / f"{key}.json").read_bytes()) for key in SOURCES}
    with patch("stats.update_cache", return_value=(12, 0)):
        return summarize(data, "test", [])


class ProfileTests(TestCase):
    def test_incomplete_page(self):
        with self.assertRaises(ValueError):
            parse_page(ORG, "<html>unavailable</html>", 1)

    def test_version_identity(self):
        release = dict(name="hClans", version="v1", source="Modrinth", stamp=600, url="https://modrinth.com/")
        releases = [release, dict(release, version="1", stamp=610), dict(release, version="2", stamp=620)]
        self.assertEqual([r["version"] for r in latest(releases, False)], ["2", "1"])

    def test_profile_sections(self):
        data = snapshot()
        self.assertGreaterEqual(data["resources"], 1)
        self.assertEqual(len(data["all_releases"]), 5)
        for ru in (True, False):
            source = "intro\n<!-- metrics --><!-- /metrics -->\n<!-- releases --><!-- /releases -->"
            source += "\n<!-- graph --><!-- /graph -->\nend"
            updated = refresh(source, data, "1" * 40, ru)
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
