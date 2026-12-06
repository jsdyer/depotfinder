# Depot Finder

[Plan a recycling trip](https://coolcode.ca/depotfinder/). Choose a directory, a community or a named example. The first view shows rechargeable battery listings in Winnipeg. Each bar counts how many matching listings also name another material. Select a bar to require that item too. Remove a chip to broaden the results, or replace all materials with the dropdown. Each row counts once per label. Several listings may share an address.

Try [Nova Scotia electronics](https://coolcode.ca/depotfinder/?example=nova-scotia-electronics#overlap). Pick used paint and check the addresses below the chart. In B.C., compare [Langley and Walnut Grove](https://coolcode.ca/depotfinder/results/langley-electronics-and-paint/). Open the operator’s page to confirm the exact item, limits and hours.

The community menu uses the source’s exact place field. Typed searches include names, addresses and postal codes, including rows without a municipality. Typing replaces a named place. A directory explicitly chosen with a region button stays selected while typing. Only matching named public examples go in the address bar. All searches run in the browser. Selecting an operator or map link opens an external site.

<!-- coolcode:guide -->
Try electronics across Nova Scotia and choose the used paint bar to find places that list both. Remove a material to see other combinations. B.C. includes a manually reviewed selection of Lower Mainland Return-It locations, including Langley and Walnut Grove. Check the operator’s listing before travelling.
<!-- /coolcode:guide -->

## Sources and reuse

- The [Manitoba Government depot layer](https://geoportal.gov.mb.ca/datasets/manitoba::recycling-depot-locations/about) identifies locations marked active and which materials they receive. The app retains each published location ID, address, nearest city, contact details and positive material flags. The check date describes when we read the source. Individual depot updates may be older. Site records may share an address and listings with no published municipality remain searchable by depot name, address or material. The source does not guarantee that a site is open today. Contains information from the Government of Manitoba, licensed under the [OpenMB Information and Data Use License (Manitoba.ca/OpenMB)](https://www.gov.mb.ca/legal/copyright.html).
- The [City of Calgary operational directory](https://www.calgary.ca/waste/drop-off/community-recycling-depots.html) provides addresses, map links and accepted residential recycling streams. Only community depots with an explicit street location in that directory are searchable. The City separately links Eco Centre addresses, hours and fees. The collector checks the [Calgary recycling depot feature layer](https://services1.arcgis.com/AVP60cs0Q9PEA8rH/ArcGIS/rest/services/Recycling_Depot/FeatureServer/0) against the operational list by name, ignoring spaces and punctuation. The directory takes precedence for current addresses, new entries and removals. Calgary community bin rules apply citywide. They do not establish collection of paint, electronics or batteries at those bins. Contains information licensed under the [Open Government Licence – City of Calgary](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa).
- [Divert NS’s Enviro-Depot directory](https://divertns.ca/find-depot) publishes the provincial network’s addresses, coordinates, contacts and accepted material labels for each listing. [Nova Scotia identifies Divert NS as the regulated beverage program’s operator](https://novascotia.ca/nse/waste/beverage.container.deposit.refund.program.asp). The searchable results carry only each depot’s listed materials. Program affiliations such as Circular Materials appear separately. A mobile stop links to its official schedule. A record whose complete hours field says closed is excluded; ordinary weekly closure days are retained. A source check does not confirm that a depot is open now. Reuse of factual fields is attributed directly to Divert NS.
- The [Return-It directory](https://www.return-it.ca/locations/) supplies a manually reviewed selection of Lower Mainland depots. Each listing links directly to its own record. The selection includes the published address, phone and broad material headings. Express is a service and is excluded from material counts. “Electronics” corresponds to end-of-life electronics. “Batteries (check type)” retains the broad category without assuming a specific chemistry. The review date applies only to this selection. Other B.C. sites and additional operator programs may exist.
- Source-specific material categories remain distinct. For example, a Manitoba blue-box flag supplies no item-level list. Nova Scotia’s “Used paint” and “Household batteries” labels remain distinct from broader Manitoba paint and rechargeable-battery categories.
- The complete browser-ready export is [data/depots.json](https://coolcode.ca/depotfinder/data/depots.json). In that export, use `review_dates` for the date of each source. The legacy `checked_at` timestamp applies only to the three weekly inputs. The small [data/status.json](https://coolcode.ca/depotfinder/data/status.json) reports the last successful UTC collection date, source counts, GIS-only Calgary locations, new entries in its operational directory and the Divert NS inclusion/exclusion counts. Its existing `location_count` and `source_counts` still cover weekly inputs only. Use `manual.bc` for the B.C. count and date, and `searchable_count` for the combined total.

## Expand or customize

Edit the starting material, place, directory labels, page size, initial number of chart bars or saved guides in `config/search.json`. Each guide has a unique URL slug, source, place, material, title and interpretation. The default scope matches the publisher’s exact municipality. Use `"scope": "source"` to show a material throughout one publisher’s directory. Use `also` for a list of other required material labels, `label` for a short button name and `featured: true` to show the example above the fold. Add a matching `use_cases` entry to `tool.json` to feature it on the hub. Calgary’s allowlist in `config/sources.json` matches labels on the municipal directory. Manitoba entries map named fields to their human-readable labels. The Divert NS section maps explicit source labels to display names and identifies program labels to keep out of material matches. Other source material labels pass through verbatim. Verify new field definitions, source terms and acceptance rules before editing. All cities and materials in the snapshot are available in the search.

Edit `config/bc.json` to add individual Return-It records. Give each a unique slug ID, a direct official listing URL and the exact address, phone and supported categories from that page. Review all included listings before advancing `reviewed`. The weekly collector never changes this date. The build combines this file with the weekly snapshot and checks for duplicate IDs and invalid B.C. URLs.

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

The offline build combines `web/data/depots.json` and the reviewed B.C. selection. On Wednesdays at 11:23 UTC the **Refresh recycling depot listings** Action fetches the Manitoba, Calgary and Nova Scotia directories, checks the complete ArcGIS ID sets, validates and builds the site, commits the updated snapshot, and dispatches Pages. A failed refresh leaves the last published site in place. To retry, dispatch `refresh.yml`. The schedule guard covers this workflow. Use GitHub Actions as the Pages source and `pages.yml` to test and publish the main branch. HTML result guides and `sitemap.xml` are rebuilt from the same records as the interactive directory.

### Nova Scotia worked searches

[Browse the provincial beverage-return directory](https://coolcode.ca/depotfinder/results/nova-scotia-beverage-container-depots/). [Halifax refundable beverage containers](https://coolcode.ca/depotfinder/results/halifax-beverage-container-recycling/) and [Dartmouth electronics](https://coolcode.ca/depotfinder/results/dartmouth-electronics-recycling/) use exact published place and material matches. Search other communities, partial postal codes and depot names on the main page. Maps use the coordinates in the operator’s directory. The source covers Enviro-Depot participants throughout Nova Scotia and omits other collection programs unless the operator lists them.

Saved guides filter their published listings locally by name or address. Calgary quadrant buttons use the quadrant in each listed address. Show all restores every entry, including any without a quadrant. The full directory remains readable without JavaScript.
