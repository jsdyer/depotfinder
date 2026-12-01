# Depot Finder

[Find a recycling drop-off in Manitoba or Calgary](https://coolcode.ca/depotfinder/). Select a material, then search by town, postal code, depot or street. The browser starts with rechargeable batteries in Winnipeg. A named example selects entries that the publisher places in that exact municipality. Editing the place searches all name and address fields. Search results identify entries where the source omits the municipality. Every filter runs on the saved public dataset. No API key, sign-in or geocoder is needed. Operator and map links visit external websites only when selected.

<!-- coolcode:guide -->
Choose rechargeable batteries in Winnipeg or paint in Brandon to see the province’s site-specific material flags, address and listed contact details. Calgary’s cardboard guide uses the City’s operational address list. Check with the depot about hours, item condition and quantities before travelling.
<!-- /coolcode:guide -->

## Sources and reuse

- The [Manitoba Government depot layer](https://geoportal.gov.mb.ca/datasets/manitoba::recycling-depot-locations/about) identifies locations marked active and which materials they receive. The app retains each published location ID, address, nearest city, contact details and positive material flags. The check date describes when we read the source. Individual depot updates may be older. Site records may share an address and listings with no published municipality remain searchable by depot name, address or material. The source does not guarantee that a site is open today. Contains information from the Government of Manitoba, licensed under the [OpenMB Information and Data Use License (Manitoba.ca/OpenMB)](https://www.gov.mb.ca/legal/copyright.html).
- The [City of Calgary operational directory](https://www.calgary.ca/waste/drop-off/community-recycling-depots.html) provides addresses, map links and accepted residential recycling streams. Only community depots with an explicit street location in that directory are searchable. The City separately links Eco Centre addresses, hours and fees. The collector checks the [Calgary recycling depot feature layer](https://services1.arcgis.com/AVP60cs0Q9PEA8rH/ArcGIS/rest/services/Recycling_Depot/FeatureServer/0) against the operational list by name, ignoring spaces and punctuation. The directory takes precedence for current addresses, new entries and removals. Calgary community bin rules apply citywide. They do not establish collection of paint, electronics or batteries at those bins. Contains information licensed under the [Open Government Licence – City of Calgary](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa).
- Source-specific material categories remain distinct. For example, a Manitoba blue-box flag supplies no item-level list. B.C. and Nova Scotia link to the relevant official locators. Their records are outside the saved directory.
- The complete browser-ready export is [data/depots.json](https://coolcode.ca/depotfinder/data/depots.json). The small [data/status.json](https://coolcode.ca/depotfinder/data/status.json) reports the last successful UTC collection date, source counts, GIS-only locations and new entries in Calgary’s operational directory.

## Expand or customize

Edit the starting material, place, page size or saved guides in `config/search.json`. Each guide has a unique URL slug, source, published city, material, title and interpretation. Add a matching `use_cases` entry to `tool.json` to feature it on the hub. Calgary’s allowlist in `config/sources.json` matches labels on the municipal directory. Manitoba entries map named fields to their human-readable labels. Verify new field definitions, source terms and acceptance rules before editing. All cities and materials in the snapshot are available in the search.

## Refresh, test and publish

```sh
python3 scripts/refresh.py
python3 -m unittest discover -s tests -v
node --test tests/*.test.mjs
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
python3 -m http.server --directory dist 8000
```

The build reads the committed snapshot in `web/data/depots.json` and works offline. On Wednesdays at 11:23 UTC the **Refresh recycling depot listings** Action fetches both sources, checks the complete ArcGIS ID sets, validates and builds the site, commits the updated snapshot, and dispatches Pages. A failed refresh leaves the last published site in place. To retry, dispatch `refresh.yml`. The schedule guard covers this workflow. Use GitHub Actions as the Pages source and `pages.yml` to test and publish the main branch. HTML result guides and `sitemap.xml` are rebuilt from the same records as the interactive directory.
