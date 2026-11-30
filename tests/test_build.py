from pathlib import Path
import json
import sys
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build
from profiles import make_pages, slug
from refresh import collect


class RadonTests(unittest.TestCase):
    def test_sources_and_indexes(self):
        data = json.loads((ROOT / "web/data/catalogue.json").read_text())
        rows = data["records"]
        self.assertEqual(len(rows), 121)
        self.assertEqual(sum(r["tested"] for r in rows), 13807)
        self.assertEqual(sum(r["csv_n"] for r in rows), 13814)
        self.assertEqual(sum(r["censored"] for r in rows), 2585)
        self.assertEqual(sum(r["tested"] != r["csv_n"] for r in rows), 28)
        self.assertEqual(build.build(), len(rows) + 2)
        urls = [
            i.text
            for i in ET.parse(ROOT / "dist/sitemap.xml").iter()
            if i.tag.endswith("loc")
        ]
        self.assertEqual(len(set(urls)), len(rows) + 2)
        for r in rows:
            page = (ROOT / "dist/results" / slug(r) / "index.html").read_text()
            self.assertIn('rel="canonical"', page)
            self.assertIn("CSV readings below 15", page)

    def test_preserves_censored_result_and_rejects_unknown(self):
        table = (
            "<table><caption>Table 5: Raw</caption><tr>"
            + "".join(
                "<th>" + v + "</th>"
                for v in [
                    "Province or Territory",
                    "Health Region",
                    "Health Region Name",
                    "Number of Survey Participants",
                ]
            )
            + "</tr><tr>"
            + "".join(
                "<td>" + v + "</td>"
                for v in [
                    "BC",
                    "9999",
                    "A region outside defaults",
                    "1",
                    "100.0",
                    "0.0",
                    "0.0",
                    "0.0",
                ]
            )
            + "</tr></table>"
        )
        csv = "ResultNumber,HealthRegionCode2007,AverageRadonConcentrationInBqPerM3\n1,9999,<15\n"
        data = collect(table, csv)
        self.assertEqual(data["records"][0]["censored"], 1)
        with self.assertRaises(ValueError):
            collect(table, csv.replace("<15", "unknown"))
