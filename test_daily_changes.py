from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from growth import build
from test_profile import snapshot
from view_totals import record_views, total_views, view_description


class ChangeTests(TestCase):
    def test_build_with_automatic_date(self):
        data = snapshot()
        with TemporaryDirectory() as temp:
            path = Path(temp)
            baseline = date.today() - timedelta(days=1)
            (path / "downloads.csv").write_text(f"date,m,r,o,g,b,total\n{baseline},1,2,3,4,5,15\n")
            with patch("growth.dashboard"), patch("growth.annual_chart"):
                build(path, data)
            self.assertEqual(sum(data["download_changes"].values()), sum(data["downloads"].values()) - 15)

    def test_repeated_refresh_uses_previous_day_and_same_rate(self):
        data = snapshot()
        day = date(2026, 12, 28)
        with TemporaryDirectory() as temp:
            path = Path(temp)
            with patch("view_totals.RATE_PERCENT", 2.5):
                record_views(path, data, day)
            before = total_views(data)
            data["downloads"]["github"] += 3
            data["view_count"] += 16
            data["telegram"]["views"] += 5
            for _ in range(2):
                record_views(path, data, day + timedelta(days=1))
                self.assertEqual(data["view_changes"]["GitHub"], 100)
                self.assertEqual(sum(data["view_changes"].values()), 121)
                self.assertEqual(total_views(data) - before, 121)
                self.assertIn("(+121)", view_description(data, "ru"))

    def test_initial_and_next_daily_baselines(self):
        data = snapshot()
        day = date(2026, 12, 28)
        with TemporaryDirectory() as temp:
            path = Path(temp)
            seed = Path(__file__).parent / "data" / "audience.json"
            (path / "audience.json").write_bytes(seed.read_bytes())
            record_views(path, data, day)
            self.assertIn("00:51", data["view_period"])
            data["view_count"] += 42
            record_views(path, data, day + timedelta(days=1))
            self.assertEqual(data["view_changes"]["SpigotMC.ru"], 42)
