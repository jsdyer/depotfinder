# Depot Finder

[Find a recycling drop-off in Manitoba, Calgary or Nova Scotia](https://coolcode.ca/depotfinder/). Select a material, then search by town, postal code, depot or street. The browser starts with rechargeable batteries in Winnipeg. A named example selects entries that the publisher places in that exact municipality. Editing the place searches all name and address fields. Search results identify entries where the source omits the municipality. The address bar follows named examples and drops the example when you change its filters. Free-text searches stay in the browser. Every filter runs on the saved public dataset. No API key, sign-in or geocoder is needed. Operator and map links visit external websites only when selected.

<!-- coolcode:guide -->
Tap a listed number to call or an email address to write. A contact field with several numbers stays readable as published. Choose rechargeable batteries in Winnipeg or paint in Brandon to see the province’s site-specific material flags, address and listed contact details. Calgary’s cardboard guide uses the City’s operational address list. In Nova Scotia, search the exact material listed at each Enviro-Depot, then open its official record and map. Halifax and Dartmouth have separate place filters. Check with the depot about hours, item condition and quantities before travelling.
<!-- /coolcode:guide -->

## Sources and reuse

- The [Manitoba Government depot layer](https://geoportal.gov.mb.ca/datasets/manitoba::recycling-depot-locations/about) identifies locations marked active and which materials they receive. The app retains each published location ID, address, nearest city, contact details and positive material flags. The check date describes when we read the source. Individual depot updates may be older. Site records may share an address and listings with no published municipality remain searchable by depot name, address or material. The source does not guarantee that a site is open today. Contains information from the Government of Manitoba, licensed under the [OpenMB Information and Data Use License (Manitoba.ca/OpenMB)](https://www.gov.mb.ca/legal/copyright.html).
- The [City of Calgary operational directory](https://www.calgary.ca/waste/drop-off/community-recycling-depots.html) provides addresses, map links and accepted residential recycling streams. Only community depots with an explicit street location in that directory are searchable. The City separately links Eco Centre addresses, hours and fees. The collector checks the [Calgary recycling depot feature layer](https://services1.arcgis.com/AVP60cs0Q9PEA8rH/ArcGIS/rest/services/Recycling_Depot/FeatureServer/0) against the operational list by name, ignoring spaces and punctuation. The directory takes precedence for current addresses, new entries and removals. Calgary community bin rules apply citywide. They do not establish collection of paint, electronics or batteries at those bins. Contains information licensed under the [Open Government Licence – City of Calgary](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa).
- [Divert NS’s Enviro-Depot directory](https://divertns.ca/find-depot) publishes the provincial network’s addresses, coordinates, contacts and accepted material labels for each listing. [Nova Scotia identifies Divert NS as the regulated beverage program’s operator](https://novascotia.ca/nse/waste/beverage.container.deposit.refund.program.asp). The searchable results carry only each depot’s listed materials. Program affiliations such as Circular Materials appear separately. A mobile stop links to its official schedule. A record whose complete hours field says closed is excluded; ordinary weekly closure days are retained. A source check does not confirm that a depot is open now. Reuse of factual fields is attributed directly to Divert NS.
- Source-specific material categories remain distinct. For example, a Manitoba blue-box flag supplies no item-level list. B.C. links to its official locators. Nova Scotia’s “Used paint” and “Household batteries” labels remain distinct from broader Manitoba paint and rechargeable-battery categories.
- The complete browser-ready export is [data/depots.json](https://coolcode.ca/depotfinder/data/depots.json). The small [data/status.json](https://coolcode.ca/depotfinder/data/status.json) reports the last successful UTC collection date, source counts, GIS-only Calgary locations, new entries in its operational directory and the Divert NS inclusion/exclusion counts.

## Expand or customize

Edit the starting material, place, page size or saved guides in `config/search.json`. Each guide has a unique URL slug, source, place, material, title and interpretation. The default scope matches the publisher’s exact municipality. Use `"scope": "source"` to show a material throughout one publisher’s directory. Add a matching `use_cases` entry to `tool.json` to feature it on the hub. Calgary’s allowlist in `config/sources.json` matches labels on the municipal directory. Manitoba entries map named fields to their human-readable labels. The Divert NS section maps explicit source labels to display names and identifies program labels to keep out of material matches. Other source material labels pass through verbatim. Verify new field definitions, source terms and acceptance rules before editing. All cities and materials in the snapshot are available in the search.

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

The build reads the committed snapshot in `web/data/depots.json` and works offline. On Wednesdays at 11:23 UTC the **Refresh recycling depot listings** Action fetches all three directories, checks the complete ArcGIS ID sets, validates and builds the site, commits the updated snapshot, and dispatches Pages. A failed refresh leaves the last published site in place. To retry, dispatch `refresh.yml`. The schedule guard covers this workflow. Use GitHub Actions as the Pages source and `pages.yml` to test and publish the main branch. HTML result guides and `sitemap.xml` are rebuilt from the same records as the interactive directory.

### Nova Scotia worked searches

[Browse the provincial beverage-return directory](https://coolcode.ca/depotfinder/results/nova-scotia-beverage-container-depots/). [Halifax refundable beverage containers](https://coolcode.ca/depotfinder/results/halifax-beverage-container-recycling/) and [Dartmouth electronics](https://coolcode.ca/depotfinder/results/dartmouth-electronics-recycling/) use exact published place and material matches. Search other communities, partial postal codes and depot names on the main page. Maps use the coordinates in the operator’s directory. The source covers Enviro-Depot participants throughout Nova Scotia and omits other collection programs unless the operator lists them.
