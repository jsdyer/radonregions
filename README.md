# Radon Regions

[Compare Canadian home radon survey regions](https://coolcode.ca/radonregions/). Search and rank historical samples by the share above 200 or 600 Bq/m³. The comparison starts with Okanagan and Fraser East. Choose any two of the survey’s historical regions or use the province and territory directory to open a permanent result.

Order matching historical regions by share, number of homes tested or name. The comparison shows both thresholds on the same 0–100% scale. Swap regions reverses the pair in the shareable link.

<!-- coolcode:guide -->
Find a historical region by name or code, filter out small samples and switch between readings above 200 and 600 Bq/m³. Compare two regions and see separate provincial estimates for residents. Even a zero in the survey leaves the level in your own home unknown.
<!-- /coolcode:guide -->

## Data and interpretation

Health Canada’s [2012 final report, Table 5](https://www.canada.ca/en/health-canada/services/environmental-workplace-health/reports-publications/radiation/cross-canada-survey-radon-concentrations-homes-final-report-health-canada-2012.html) gives the raw regional percentages and the exact sample size used with them. Tests covered two fall/winter seasons. The study used 2007 provincial health regions and combined two regions in Manitoba and three in Saskatchewan, yielding 121 survey regions. Raw regional proportions describe sampled homes. See Tables 3 and 4 for published population-weighted summaries and [Health Canada’s current guidance](https://www.canada.ca/en/health-canada/services/health-risks-safety/radiation/radon/testing-your-home.html) for testing an individual home.

The report includes 13,807 valid results. The [open measurement CSV and dictionary](https://open.canada.ca/data/en/dataset/b3bad1b0-32d4-4656-8a64-59b43900d482) include 13,814 readings from homes with a known test duration of at least 30 days. Counts differ in 28 regions. The sources provide no row-by-row reconciliation. We keep Table 5 denominators with its rounded percentages and present the CSV row count separately. Of the CSV readings, 2,585 are marked below the detection limit of 15 Bq/m³. We count the censored observations without assigning them numerical values. No postal areas or household records are distributed. The open-data release is under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).

The above-200 total includes both higher bands. Rounding can result in a difference from their sum. The comparison reports the absolute difference in **percentage points**. A zero in a survey sample does not rule out high levels in an individual home. The chart ranks the published percentages without adjusting for sample uncertainty. The separate population figures come directly from Tables 3 and 4, with no averaging of regional percentages. The [2024 survey](https://crosscanadaradon.ca/survey/) is shown only as context. It estimates houses at or above the guideline and cannot be subtracted from the earlier estimate for people to infer a trend. Search terms stay local. Comparisons run locally and contain only the chosen region codes in the URL.

## Expand or customize

1. Edit `web/config.json` to change the two default region codes, add a pair to the preset comparisons or change `visible_regions` (the initial number of chart rows). Browsing and permanent pages use the complete source, independently of presets.
2. Run `python3 scripts/refresh.py` with internet access to reproduce the fixed-edition aggregate snapshot from the final report and public CSV. No key or scheduled collection is needed. The script verifies identifiers, percentages, censoring, population tables and regional coverage before replacing the snapshot. A later survey requires a separate source edition and geography.
3. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. The offline build writes the app, result directory, regional profiles and canonical sitemap under `dist/`. Start `python3 -m http.server --directory dist` to preview. For browser tests install `tests/browser-requirements.txt` and Chromium, then run `python3 tests/browser_smoke.py`.
4. Push to main. The GitHub Pages workflow runs the tests, rebuilds the static site and deploys a passing build.
