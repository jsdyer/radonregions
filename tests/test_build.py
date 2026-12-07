from pathlib import Path
import json
import sys
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build
from profiles import make_pages, slug
from refresh import collect, weighted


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

    def test_weighted_tables_are_separate_and_checked(self):
        data = json.loads((ROOT / "web/data/catalogue.json").read_text())
        people = data["people_above_200_pct"]
        self.assertEqual(set(people), {r["province"] for r in data["records"]} | {"Canada"})
        self.assertEqual((people["Canada"], people["BC"], people["NU"]), (6.9, 3.9, 0))
        def grid(n, code):
            extra = "<tr><th>Province</th></tr>" if n == 3 else ""
            return (f"<table><caption>Table {n}: Population-Weighted</caption>{extra}"
                    "<tr><th>% Above 200 Bq/m3</th></tr>"
                    f"<tr><td>{code}</td><td>90</td><td>9</td><td>1</td><td>10</td></tr></table>")
        report = grid(3, "AB") + grid(4, "Canada")
        self.assertEqual(weighted(report, {"AB"}), {"AB":10, "Canada":10})
        with self.assertRaises(ValueError):
            weighted(report, {"AB","BC"})
        with self.assertRaises(ValueError):
            weighted(report.replace(">90<", ">50<"), {"AB"})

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
