from collections import defaultdict
from html import escape
import re
import unicodedata

PROVINCES = dict(
    AB="Alberta",
    BC="British Columbia",
    MB="Manitoba",
    NB="New Brunswick",
    NL="Newfoundland and Labrador",
    NS="Nova Scotia",
    NT="Northwest Territories",
    NU="Nunavut",
    ON="Ontario",
    PE="Prince Edward Island",
    QC="Quebec",
    SK="Saskatchewan",
    YT="Yukon",
)
MEASURES = [
    ("tested", "Homes in Table 5"),
    ("below", "Below 200 Bq/m³"),
    ("mid", "200 to 600 Bq/m³"),
    ("high", "Above 600 Bq/m³"),
    ("above", "Above 200 Bq/m³ (total)"),
    ("csv_n", "Records in the open CSV"),
    ("censored", "CSV readings below 15 Bq/m³"),
]


def brief(r):
    return r["name"].removesuffix(" Health Service Delivery Area")


def slug(r):
    text = (
        unicodedata.normalize("NFKD", brief(r))
        .encode("ascii", "ignore")
        .decode()
        .lower()
    )
    return re.sub("[^a-z0-9]+", "-", text).strip("-") + "-" + r["code"]


def pct(n):
    return f"{n:.1f}%"


def display(r, k):
    return str(r[k]) if k in ("tested", "csv_n", "censored") else pct(r[k])


def table(records):
    labels = "".join(f'<th scope="col">{escape(brief(r))}</th>' for r in records)
    rows = "".join(
        '<tr><th scope="row">'
        + label
        + "</th>"
        + "".join("<td>" + display(r, k) + "</td>" for r in records)
        + "</tr>"
        for k, label in MEASURES
    )
    return f'<div class="scroll"><table><caption>2009–2011 survey results</caption><thead><tr><th scope="col">Measurement</th>{labels}</tr></thead><tbody>{rows}</tbody></table></div>'


def overview(a, b):
    return f'{brief(a)} reported {pct(a["above"])} of {a["tested"]} tested homes above 200 Bq/m³. In {brief(b)}, the figure was {pct(b["above"])} of {b["tested"]}. The gap was {abs(a["above"]-b["above"]):.1f} percentage points.'


def method(data):
    rows = data["records"]
    total = sum(r["tested"] for r in rows)
    csv_n = sum(r["csv_n"] for r in rows)
    low = sum(r["censored"] for r in rows)
    diff = sum(r["tested"] != r["csv_n"] for r in rows)
    return f"""<section><h2>What these figures measure</h2><p>Health Canada recruited homeowners by telephone and tested participating homes in the fall and winter of 2009–10 and 2010–11. Table 5 uses the 2007 health regions, combining two northern Manitoba regions and three northern Saskatchewan regions. Names and boundaries can differ from today’s.</p>
<p>Each percentage uses tested homes in that region. Regions had different sample sizes. The above-200 total overlaps the two higher bands and can differ from their sum because of rounding. Province and national estimates in Tables 3 and 4 use population weights.</p>
<p>The 2012 final report includes {total:,} valid results. The open measurement file contains {csv_n:,} readings and differs in {diff} regional sample counts. Of these readings, {low:,} are given only as below 15 Bq/m³. We preserve those readings as a count and use Table 5 for its own percentages and denominators. The open-file description includes homes with a known test duration of at least 30 days. The sources do not provide a row-by-row reconciliation.</p>
<p>These historical regional samples cannot determine exposure in an individual home. Health Canada recommends a long-term home test of at least three months. <a href="https://www.canada.ca/en/health-canada/services/health-risks-safety/radiation/radon/testing-your-home.html">Read the current home testing guidance</a>.</p></section>"""


def make_pages(data, config):
    records = data["records"]
    for r in records:
        name = brief(r)
        prov = PROVINCES[r["province"]]
        desc = f'Health Canada reported {pct(r["above"])} of {r["tested"]} tested homes above 200 Bq/m³ in {r["name"]}, {r["province"]}, during the 2009–2011 survey.'
        peers = [s for s in records if s["province"] == r["province"] and r != s]
        compare = next(
            (
                c
                for c in config["default"]
                if c != r["code"] and (any(s["code"] == c for s in peers) or not peers)
            ),
            (peers or records)[0]["code"],
        )
        links = "".join(
            f'<li><a href="../{slug(s)}/">{escape(brief(s))}</a> · {s["tested"]} tested homes, {pct(s["above"])} above 200 Bq/m³</li>'
            for s in peers
        )
        related = (
            f"<section><h2>Other survey regions in {escape(prov)}</h2><ul>{links}</ul></section>"
            if links
            else ""
        )
        body = f'<section class="panel"><h2>{escape(name)} survey profile</h2><p>Health region {r["code"]} · {escape(prov)}</p>{table([r])}<p><a href="../../?a={r["code"]}&amp;b={compare}">Compare this region with another</a></p></section>{related}{method(data)}'
        yield dict(
            slug=slug(r),
            title=name + " home radon survey results",
            name=name,
            province=prov,
            code=r["code"],
            description=desc,
            html=body,
            summary=f'{r["tested"]} homes · {pct(r["above"])} above 200 Bq/m³',
        )


def directory(pages):
    grouped = defaultdict(list)
    for p in pages:
        grouped[p["province"]].append(p)
    return "".join(
        "<section><h2>"
        + escape(prov)
        + '</h2><ul class="directory">'
        + "".join(
            f'<li><a href="{p["slug"]}/">{escape(p["name"])}</a><br><small>Region {p["code"]} · {p["summary"]}</small></li>'
            for p in sorted(group, key=lambda p: p["name"])
        )
        + "</ul></section>"
        for prov, group in sorted(grouped.items())
    )


def homepage(data, config, pages):
    records = {r["code"]: r for r in data["records"]}
    a, b = [records[k] for k in config["default"]]

    def options(current):
        return "".join(
            f'<option value="{r["code"]}"{" selected" if r==current else ""}>{escape(r["province"]+" · "+brief(r)+" ("+r["code"]+")")}</option>'
            for r in sorted(records.values(), key=lambda r: (r["province"], r["name"]))
        )

    examples = "".join(
        f'<a href="?a={a}&amp;b={b}">{escape(brief(records[a]))} and {escape(brief(records[b]))}</a>'
        for a, b in config["examples"]
    )
    return f"""<form id="compare-form"><label>First health region<select id="a" name="a">{options(a)}</select></label><label>Second health region<select id="b" name="b">{options(b)}</select></label><button type="submit">Compare regions</button></form>
<p class="examples"><strong>Try a comparison</strong> {examples}</p><section class="panel"><h2 id="pair">{escape(brief(a))} and {escape(brief(b))}</h2><p role="status" id="summary">{escape(overview(a,b))}</p><div id="bands">{table([a,b])}</div><p id="profile-links"><a href="results/{slug(a)}/">{escape(brief(a))} survey profile</a> · <a href="results/{slug(b)}/">{escape(brief(b))} survey profile</a></p></section>
<p><a href="results/">Browse all {len(records)} regional survey profiles by province and territory</a>.</p>{method(data)}<p class="context">The comparison runs in your browser. A shared URL includes only the two selected historical region codes.</p>"""


def schema(data, base):
    return [
        {
            "@type": "Dataset",
            "@id": base + "#dataset",
            "name": "Cross-Canada Survey of Radon Concentrations in Homes",
            "description": "Published Table 5 percentages and regional measurement-file counts for the 2009–2011 survey.",
            "creator": {"@type": "Organization", "name": "Health Canada"},
            "isBasedOn": [data["report"], data["release"]],
            "license": "https://open.canada.ca/en/open-government-licence-canada",
            "temporalCoverage": "2009/2011",
            "url": base,
            "distribution": {
                "@type": "DataDownload",
                "encodingFormat": "application/json",
                "contentUrl": base + "data/catalogue.json",
            },
        }
    ]
