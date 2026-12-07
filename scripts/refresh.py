"""Reproduce Tables 3–5 and reconcile per-region counts with the public measurement CSV."""

from collections import Counter
import csv
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPORT = "https://www.canada.ca/en/health-canada/services/environmental-workplace-health/reports-publications/radiation/cross-canada-survey-radon-concentrations-homes-final-report-health-canada-2012.html"
RELEASE = "https://open.canada.ca/data/en/dataset/b3bad1b0-32d4-4656-8a64-59b43900d482"
CSV = "https://open.canada.ca/data/dataset/b3bad1b0-32d4-4656-8a64-59b43900d482/resource/1bf4724b-8f38-4932-9c32-e11a45011dcf/download/radon-concentration.csv"


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.caption = self.row = self.cell = None
        self.table = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.table = {"caption": "", "rows": []}
            self.tables.append(self.table)
        elif self.table is not None:
            if tag == "caption":
                self.caption = []
            if tag == "tr":
                self.row = []
            if tag in ("th", "td"):
                self.cell = []

    def handle_endtag(self, tag):
        if self.table is None:
            return
        if tag == "caption" and self.caption is not None:
            self.table["caption"] = "".join(self.caption).strip()
            self.caption = None
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.table["rows"].append(self.row)
            self.row = None
        if tag == "table":
            self.table = None

    def handle_data(self, text):
        if self.cell is not None:
            self.cell.append(text)
        if self.caption is not None:
            self.caption.append(text)


def collect(report, measurements):
    tables = Tables()
    tables.feed(report)
    [table] = [t for t in tables.tables if t["caption"].startswith("Table 5:")]
    if table["rows"][0][:4] != [
        "Province or Territory",
        "Health Region",
        "Health Region Name",
        "Number of Survey Participants",
    ]:
        raise ValueError("Source table changed")
    counts, censored = Counter(), Counter()
    reader = csv.DictReader(io.StringIO(measurements))
    seen = set()
    for row in reader:
        ident = row["ResultNumber"].strip()
        code = row["HealthRegionCode2007"].strip()
        value = row["AverageRadonConcentrationInBqPerM3"].strip()
        if not ident and not code and not value:
            continue
        if not ident.isdigit() or ident in seen or not re.fullmatch(r"\d{4}", code):
            raise ValueError("Invalid measurement identity")
        seen.add(ident)
        if value == "<15":
            censored[code] += 1
        elif not value.isdigit():
            raise ValueError(f"Unexpected concentration {value!r}")
        counts[code] += 1
    records = []
    for province, code, name, n, *bands in table["rows"][1:]:
        if len(bands) != 4 or code not in counts:
            raise ValueError("Regional table/CSV mismatch")
        below, mid, high, above = map(float, bands)
        if (
            abs(below + above - 100) > 0.11
            or abs(mid + high - above) > 0.21
            or int(n) <= 0
        ):
            raise ValueError("Invalid survey band percentages")
        records.append(
            dict(
                code=code,
                province=province,
                name=name,
                tested=int(n),
                below=below,
                mid=mid,
                high=high,
                above=above,
                csv_n=counts[code],
                censored=censored[code],
            )
        )
    codes = [r["code"] for r in records]
    if len(codes) != len(set(codes)) or set(codes) != set(counts):
        raise ValueError("Duplicate or missing health region")
    return dict(
        edition="2012 final report", report=REPORT, release=RELEASE, records=records
    )


def weighted(report, provinces):
    """Keep the reported population percentages separate from home samples."""
    parser = Tables()
    parser.feed(report)
    values = {}
    for number, skip in [(3, 2), (4, 1)]:
        [table] = [t for t in parser.tables if t["caption"].startswith(f"Table {number}:")]
        if "Population-Weighted" not in table["caption"] or table["rows"][skip-1][-1] != "% Above 200 Bq/m3":
            raise ValueError("Weighted table changed")
        for code, low, mid, high, above in table["rows"][skip:]:
            value = float(above)
            if (code in values or not 0 <= value <= 100 or abs(float(low)+value-100) > .11
                    or abs(float(mid)+float(high)-value) > .21):
                raise ValueError("Invalid population percentage")
            values[code] = value
    if set(values) != set(provinces) | {"Canada"}:
        raise ValueError("Incomplete geographic coverage")
    return values


def fetch(url):
    with urlopen(
        Request(url, headers={"User-Agent": "CoolCode.ca Radon Regions"}), timeout=90
    ) as r:
        return r.read().decode("utf-8-sig" if url == REPORT else "cp1252")


def main():
    report = fetch(REPORT)
    data = collect(report, fetch(CSV))
    data["people_above_200_pct"] = weighted(report, {r["province"] for r in data["records"]})
    path = ROOT / "web/data/catalogue.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    temp.replace(path)
    print(f"Collected {len(data['records'])} survey regions")


if __name__ == "__main__":
    main()
