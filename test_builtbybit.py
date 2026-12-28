from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from download_counts import compare
from growth import record
from sections import metric_block
from stats.builtbybit import AUTHOR, builtbybit, catalog, resource
from stats.yearbook import measured_changes
from test_profile import snapshot
from view_totals import record_views, total_views


class BuiltByBitTests(TestCase):
    @patch("stats.builtbybit.sleep")
    @patch("stats.builtbybit.page")
    def test_public_catalog(self, page, sleep):
        owner = '<a href="/members/he3haukax.586493/">He3haukaX</a>'
        first = '<a href="/resources/one.101/">One</a>'
        second = '<a href="/resources/two.102/">Two</a>'
        another = '<a href="/resources/three.103/">Three</a>'
        index = owner + " 3 resources 0 purchases 21 downloads " + first * 2 + second
        index += f'<a href="{AUTHOR}?page=2">2</a>'
        details = owner + "<h1>One <span>v1.2</span></h1>50 Views 4 Downloads Dec 25, 2026 Published"
        page.side_effect = [index, owner + another, details, details.replace("One", "Two"),
                            details.replace("One", "Three")]
        data = builtbybit("test")
        self.assertEqual(data["projects"], ["One", "Two", "Three"])
        self.assertEqual(data["downloads"], 12)
        self.assertEqual(data["views"], 150)
        self.assertEqual(data["releases"][0]["version"], "1.2")
        page.side_effect = [owner + " 2 resources 0 purchases " + first]
        with self.assertRaises(ValueError):
            catalog("test")
        with self.assertRaises(ValueError):
            resource(details.replace("586493", "1"), AUTHOR)

    def test_first_change_and_outage(self):
        day = date(2026, 12, 28)
        data = snapshot()
        self.assertIn(AUTHOR, metric_block(data, "ru"))
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "downloads.csv").write_text("date,m,r,o,g,b,total\n2026-12-27,1,2,3,4,,10\n")
            history = record(folder, data, day)
            record_views(folder, data, day)
            before = total_views(data)
            compare(data, history, day)
            self.assertNotIn("builtbybit", data["download_changes"])
            data["downloads"]["builtbybit"] += 2
            data["bbb_views"] += 7
            tomorrow = day + timedelta(days=1)
            history = record(folder, data, tomorrow)
            compare(data, history, tomorrow)
            record_views(folder, data, tomorrow)
            self.assertEqual(data["download_changes"]["builtbybit"], 2)
            self.assertEqual(total_views(data) - before, 7)
            self.assertEqual(data["view_changes"]["BuiltByBit"], 7)
            report = {"2026": {}}
            measured_changes(report, history)
            self.assertEqual(report["2026"]["growth"][-1], sum(history[day][:4]) - 10 + 2)
            data["bbb_cached"] = True
            record_views(folder, data, tomorrow)
            compare(data, history, tomorrow)
            self.assertNotIn("builtbybit", data["download_changes"])
            self.assertNotIn("BuiltByBit", data["view_changes"])
