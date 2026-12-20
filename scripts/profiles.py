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


def meter(value):
    return f'<span class="track" aria-hidden="true"><i style="width:{value}%"></i></span>'


def context(data, r):
    province = r["province"]
    people = data["people_above_200_pct"]
    return f'{PROVINCES[province]} · {pct(people[province])} of residents were estimated to live in homes above 200 Bq/m³.'


def sample(data, r):
    return f"""<article class="sample"><h3>{escape(brief(r))} · {r["province"]}</h3>
<strong class="metric">{pct(r["above"])}</strong> above 200 Bq/m³
{meter(r["above"])}<span>{r["tested"]} homes tested · {pct(r["high"])} above 600 Bq/m³</span>
<p class="weighted">{context(data, r)}</p></article>"""


def guidance(data):
    return f"""<section id="testing" class="advice"><h2>What about my home?</h2>
<p>Radon is a radioactive gas that can enter a house from the ground. Breathing it over time raises lung cancer risk. Bq/m³ measures radioactivity in a cubic metre of air. Even neighbouring homes can differ.</p>
<p><strong>A zero means none of the sampled homes exceeded the selected level.</strong> Only a test in your home can tell you its level. Health Canada recommends testing for at least three months, ideally during the heating season.</p>
<p><a href="https://www.canada.ca/en/health-canada/services/health-risks-safety/radiation/radon/testing-your-home.html">How to get a test and where to put it</a> · <a href="https://www.canada.ca/en/health-canada/services/health-risks-safety/radiation/radon/reducing-levels-home.html">What to do about a high result</a></p></section>
<section id="national"><h2>Is there a newer Canadian survey?</h2>
<p>Yes. The <a href="https://crosscanadaradon.ca/survey/">2024 national survey</a> estimated that <strong>17.8% of houses</strong> were at or above 200 Bq/m³. We keep that figure separate from the historical regional samples.</p>
<p>In the older survey, Health Canada estimated that <strong>{pct(data["people_above_200_pct"]["Canada"])} of Canadians</strong> lived in homes above 200 Bq/m³. The surveys count different things and use different samples. Subtracting these percentages would give a misleading picture of change.</p>
<details><summary>See all provincial and territorial estimates for 2009–2011</summary>
<p>Estimated share of people living in homes above 200 Bq/m³. Health Canada weighted the results by population in <a href="{escape(data["report"])}">Tables 3 and 4</a>.</p>
<ul class="weights">{''.join(f'<li><span>{PROVINCES.get(key,key)}</span><strong>{pct(v)}</strong>{meter(v)}</li>' for key,v in sorted(data['people_above_200_pct'].items(),key=lambda item:-item[1]))}</ul></details></section>"""


def explorer(data, limit):
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Set a positive initial region count")
    rows = sorted(data["records"], key=lambda r: (-r["above"], r["name"]))
    provinces = sorted({r["province"] for r in rows}, key=PROVINCES.get)
    options = ''.join(f'<option value="{key}">{PROVINCES[key]}</option>' for key in provinces)
    items = ''.join(f"""<li data-code="{r['code']}"{'' if i < limit else ' hidden'}>
<div><a href="results/{slug(r)}/">{escape(brief(r))} · {r['province']}</a><small>{r['tested']} homes tested · Region {r['code']}</small></div>
<div class="reading"><strong>{pct(r['above'])}</strong>{meter(r['above'])}</div>
<button type="button" hidden>Compare</button></li>""" for i,r in enumerate(rows))
    return f"""<p class="notice">Only a home test can tell you your level, even where the survey found no high readings. <a href="#testing">How to test your home</a> · <a href="#national">What the newer survey found</a></p>
<nav class="jumps" aria-label="Explore the survey"><a href="#compare">Compare two regions</a> · <a href="results/">Browse by province</a></nav>
<section id="regions" class="panel" data-limit="{limit}"><h2>Find a survey region</h2>
<p>Compare homes above the Canadian guideline (200 Bq/m³) or above three times that level.</p>
<div id="filters" hidden><div class="fields">
<label>Name or region code<input id="find" type="search" placeholder="Try Durham or Okanagan" autocomplete="off"></label>
<label>Province or territory<select id="province"><option value="">All of Canada</option>{options}</select></label>
<label>Show the share above<select id="level"><option value="above">200 Bq/m³</option><option value="high">600 Bq/m³</option></select></label>
<label>Minimum homes tested<input type="number" min="0" step="1" id="minimum" placeholder="Any sample size"></label></div>
<div class="rank-control"><label>Order regions<select id="order"><option value="share">Highest share first</option><option value="size">Most homes tested</option><option value="name">Region name A–Z</option></select></label>
<p class="context">Use 2007 region names. A town may belong to a larger region. <button type="button" id="reset">Reset filters</button></p></div></div>
<p id="found" role="status">Share above 200 Bq/m³ · {min(limit,len(rows))} of {len(rows)} regions</p>
<p class="context">Bars show 0–100% of tested homes in 2009–2011. A few homes can shift a small sample sharply. <span id="against" hidden></span></p>
<ul class="ladder" id="ranked">{items}</ul>
<button id="more" hidden type="button" aria-controls="ranked">Show all matches</button>
<p><a href="results/">Browse all {len(rows)} historical profiles</a> · <a href="#sources">Survey sources</a></p></section>"""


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
        body = f'<section class="panel"><h2>{escape(name)} survey profile</h2><p>Health region {r["code"]} · {escape(prov)}</p>{sample(data,r)}<p>Bars run from 0 to 100%. The regional figure counts tested homes. The provincial or territorial estimate counts people and uses population weights. <a href="#testing">How to test your home</a> · <a href="#national">See newer national evidence</a></p>{table([r])}<p><a href="../../?a={r["code"]}&amp;b={compare}#compare">Compare this region with another</a></p></section>{guidance(data)}{related}{method(data)}'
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
        f'<a href="?a={a}&amp;b={b}#compare">{escape(brief(records[a]))} and {escape(brief(records[b]))}</a>'
        for a, b in config["examples"]
    )
    return f"""<section id="compare" tabindex="-1"><h2>Compare two survey regions</h2>
<noscript><p>This page shows a fixed example without JavaScript. <a href="results/">Open any regional profile</a> for its figures.</p></noscript>
<form id="compare-form" hidden><label>First health region<select id="a" name="a">{options(a)}</select></label><label>Second health region<select id="b" name="b">{options(b)}</select></label><button type="button" id="swap">Swap regions</button><button type="submit">Compare regions</button></form>
<p class="examples"><a href="#regions">↑ Find another region</a> · <strong>Try a comparison</strong> {examples}</p><section class="panel"><h2 id="pair">{escape(brief(a))} and {escape(brief(b))}</h2><p role="status" id="summary">{escape(overview(a,b))}</p><div class="cards" id="samples">{sample(data,a)}{sample(data,b)}</div>
<p class="context">Bars run from 0 to 100% of homes tested in 2009–2011. The province or territory figures underneath count people and use population weights. A zero in a sample cannot rule out a high reading at home.</p><div id="bands">{table([a,b])}</div><p id="profile-links"><a href="results/{slug(a)}/">{escape(brief(a))} survey profile</a> · <a href="results/{slug(b)}/">{escape(brief(b))} survey profile</a></p><p><a id="share" hidden href="?a={a['code']}&amp;b={b['code']}#compare">Link to this comparison</a> <a href="#regions">Choose another region from the chart</a></p></section></section>
{guidance(data)}{method(data)}<p class="context">Search terms and filters stay in your browser. The comparison link contains the two historical region codes.</p>"""


def schema(data, base):
    return [
        {
            "@type": "Dataset",
            "@id": base + "#dataset",
            "name": "Cross-Canada Survey of Radon Concentrations in Homes",
            "description": "Regional home samples, population estimates from Tables 3 and 4, and regional measurement-file counts for the 2009–2011 survey.",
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
