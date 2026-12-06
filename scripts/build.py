#!/usr/bin/env python3
"""Build a browser tool using Python's standard library; no network required."""
from datetime import date as calendar_date
from html import escape
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit

from search_metadata import add_search_metadata

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def metadata(root=ROOT):
    tool = json.loads((root / "tool.json").read_text(encoding="utf-8"))
    required = {"id", "title", "description", "category", "tags", "icon", "url", "source", "hosting", "access", "data_info"}
    if not isinstance(tool, dict) or not required <= set(tool):
        raise ValueError("tool.json has missing or unknown fields")
    for key in required - {"tags", "data_info"}:
        if not isinstance(tool[key], str) or not tool[key].strip():
            raise ValueError(f"tool.json: {key} must be a nonempty string")
    if not SLUG.fullmatch(tool["id"]) or tool["url"] != f'/{tool["id"]}/' or tool["hosting"] != "project":
        raise ValueError("Use a lowercase tool ID, matching /id/ URL and project hosting")
    if not isinstance(tool["tags"], list) or not all(isinstance(t, str) and t.strip() for t in tool["tags"]):
        raise ValueError("tags must be an array of nonempty strings")
    if tool["access"] != "browser":
        raise ValueError("This starter produces an immediately usable browser tool; use access: browser")
    info = tool["data_info"]
    if (not isinstance(info, dict) or info.get("mode") not in ("snapshot", "live", "local", "reference", "mixed")
            or not isinstance(info.get("detail"), str) or not info["detail"].strip()):
        raise ValueError("Describe the tool's inputs for its homepage card in data_info")
    guide = (root / "README.md").read_text(encoding="utf-8")
    begin, end = "<!-- coolcode:guide -->", "<!-- /coolcode:guide -->"
    if guide.count(begin) != 1 or guide.count(end) != 1 or not guide.partition(begin)[2].partition(end)[0].strip() or guide.index(begin) > guide.index(end):
        raise ValueError("Include a practical README note between the coolcode:guide markers")
    source = urlsplit(tool["source"])
    if source.scheme != "https" or not source.hostname or source.username is not None or any(c.isspace() for c in tool["source"]) or "\\" in tool["source"]:
        raise ValueError("source must be an HTTPS URL without credentials or whitespace")
    return tool


def render_page(page, tool, asset_prefix, datasets=()):
    page = page.replace("{{ASSET_PREFIX}}", asset_prefix)
    for token, key in {"TITLE": "title", "DESCRIPTION": "description", "TOOL_ID": "id", "SOURCE_URL": "source"}.items():
        placeholder = "{{" + token + "}}"
        if placeholder not in page:
            raise ValueError(f"Missing template placeholder: {placeholder}")
        page = page.replace(placeholder, escape(tool[key], quote=True))
    slug = tool["id"]
    on_coolcode = (
        slug != "coolcode-tool-template"
        and tool["source"].rstrip("/") == f"https://github.com/jsdyer/{slug}"
    )
    site_markup = {
        "{{COMMITMENTS}}": ('<p data-coolcode-commitments><small>No CoolCode account · No ads · '
                            '<a href="/about/#our-commitments">How CoolCode works</a></small></p>'),
        "{{VISIT_COUNTER}}": '<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>',
        "{{ISSUE_LINK}}": f'<a href="https://coolcode.ca/report/?tool={slug}" referrerpolicy="no-referrer">Report an issue</a>',
    }
    for placeholder, markup in site_markup.items():
        if placeholder not in page:
            raise ValueError(f"Missing template placeholder: {placeholder}")
        page = page.replace(placeholder, markup if on_coolcode else "")
    if re.search(r"\{\{[A-Z_]+\}\}", page):
        raise ValueError("Unresolved template placeholder in web/index.html")
    return add_search_metadata(page, tool, datasets=datasets)


def contact_href(value):
    """Link a single published address or number. Leave ambiguous fields intact."""
    value = (value or '').strip()
    if re.fullmatch(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", value):
        return 'mailto:' + value
    if value == '311':
        return 'tel:311'
    if re.fullmatch(r'\+?[0-9(). -]+', value):
        digits = re.sub(r'[^0-9]', '', value)
        if re.fullmatch(r'1?[2-9][0-9]{2}[2-9][0-9]{6}', digits):
            return 'tel:+1' + digits[-10:]
    return ''


def linked(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def guide_links(examples, prefix):
    return '<ul>' + ''.join('<li>' + linked(prefix + ex['slug'] + '/', ex['title']) + '</li>' for ex in examples) + '</ul>'


def wrap(title, description, path, body, prefix):
    url = 'https://coolcode.ca/depotfinder/' + path
    head = (f'<title>{escape(title)} · Depot Finder</title><meta name="description" content="{escape(description, quote=True)}">'
            f'<link rel="canonical" href="{url}"><meta property="og:title" content="{escape(title, quote=True)}">'
            f'<meta property="og:url" content="{url}"><meta property="og:description" content="{escape(description, quote=True)}">')
    return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{head}
<link rel="stylesheet" href="{prefix}style.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body data-tool-id="depotfinder"><a class="skip" href="#main">Skip to results</a><header><div class="mast wrap"><a href="https://coolcode.ca/">CoolCode.ca</a> / <a href="{prefix}">Depot Finder</a></div></header>
<main class="wrap" id="main"><section class="intro"><h1>{escape(title)}</h1><p>{escape(description)}</p><p data-coolcode-commitments>No account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p></section>{body}</main>
<footer class="wrap"><a href="{prefix}">Search all depot listings</a> · <a href="https://github.com/jsdyer/depotfinder">Sources and instructions</a></footer></body></html>'''


NOTE = '/field-notes/calgary-cardboard-and-battery-recycling/'


def source_credit(source):
    if source.get('rules'):
        return escape(source['attribution']) + ' ' + linked(source['rules'], 'Accepted items and limits')
    if source.get('license'):
        return linked(source['license'], source['attribution'])
    if not source.get('program_url'):
        return escape(source['attribution'])
    return escape(source['attribution']) + ' ' + linked(source['program_url'], 'Nova Scotia deposit-refund program')



def write_guides(stage, snapshot, settings, sources):
    index = stage / 'results'
    index.mkdir()
    examples = settings['examples']
    nav = guide_links(examples, './')
    field_note = linked(NOTE, 'Field Note on Calgary cardboard and battery recycling')
    (index / 'index.html').write_text(wrap('Recycling drop-offs by city and material',
        'Find a drop-off address and read the source’s rules for the material you want to take.',
        'results/', nav + '<p>' + field_note + '</p>', '../'))
    routes = ['', 'results/']
    for ex in examples:
        slug = ex['slug']
        if not SLUG.fullmatch(slug):
            raise ValueError('Invalid guide slug')
        required = {ex['material'], *ex.get('also', [])}
        entries = [r for r in snapshot['rows'] if r['source'] == ex['source'] and required.issubset(r['materials'])
                   and (ex.get('scope') == 'source' or r['place'].casefold() == ex['place'].casefold())]
        source = sources[ex['source']]
        date = snapshot['review_dates'][ex['source']]
        if not entries:
            raise ValueError(f'No records for saved guide {slug}; review before publishing')
        body = f'<p><strong>{len(entries)} matching listings</strong> in the source checked <time>{date}</time>. {linked("../../?example=" + slug, "Open this search and change the location or material")}.</p>'
        body += '<p>' + linked(source['url'], source['title'] + ' directory') + ' · ' + source_credit(source) + '</p>'
        if ex['source'] == 'bc':
            body += '<p>Manually reviewed selection. Check the individual Return-It pages for changes. Other depots may also accept your items.</p>'
        if ex['source'] == 'calgary':
            body += '<p>Use the city’s dedicated collection options for batteries. '+ field_note + '.</p>'
        if slug == 'calgary-cardboard-recycling':
            body += ('<p>Flatten boxes for your blue cart and close the lid. Take oversized pieces to a community depot. '
                     '<a href="https://www.calgary.ca/waste/what-goes-where/cardboard-boxes.html">City cardboard instructions</a></p>')
        body += ('<section id="narrow" hidden><label for="street">Filter these depots by name, street or postal code</label>'
                 '<input type="search" id="street" autocomplete="off"><div id="districts"></div>'
                 '<button id="reset-list" type="button">Show all</button><p id="visible-count" role="status"></p></section>'
                 '<script type="module" src="../../guide.mjs"></script><div class="cards">')
        for r in entries:
            address = ', '.join(x for x in (r['address'], r['place'], r['postal']) if x)
            body += f'<article class="card" data-address="{escape(address, quote=True)}"><h2>{escape(r["name"])}</h2><p>{escape(address)}</p>'
            body += '<p class="material">' + escape(' · '.join(sorted(required))) + '</p>'
            more = [m for m in r['materials'] if m not in required]
            if more:
                body += '<details><summary>Other accepted materials</summary><p>' + escape(' · '.join(more)) + '</p></details>'
            if r.get('source') == 'bc':
                body += '<p>' + linked(r['website'], 'Return-It listing and hours') + '</p>'
            if r.get('note'):
                body += '<p>'+escape(r['note'])+'</p>'
            if source.get('reviewed') and r['website'] != source['url']:
                body += '<p>'+linked(r['website'],'Official location and hours')+'</p>'
            if r['phone']:
                href = contact_href(r['phone'])
                contact = linked(href, r['phone']) if href else escape(r['phone'])
                body += '<p>Contact · ' + contact + '</p>'
            if r['hours']:
                body += '<p>Listed hours: ' + escape(r['hours']) + '</p>'
            if r.get('source') == 'nova-scotia':
                body += '<p>' + linked(r['website'], 'Divert NS listing and hours') + '</p>'
                if r.get('mobile'):
                    body += '<p>Mobile stop. Confirm the collection date with the operator.</p>'
            if r.get('directions'):
                body += '<p>' + linked(r['directions'], 'Map of this location') + '</p>'
            body += '</article>'
        body += '</div><p>' + linked('../', 'More recycling drop-off guides') + '</p>'
        path = 'results/' + slug + '/'
        directory = index / slug
        directory.mkdir()
        detail = ex['detail']
        if slug == 'calgary-cardboard-recycling':
            detail = (f'Find {len(entries)} Calgary community depots for residential cardboard. '
                      'Choose a quadrant or search by street, then open a map and check the City’s preparation rules.')
        (directory / 'index.html').write_text(wrap(ex['title'], detail, path, body, '../../'))
        routes.append(path)
    return routes


def include_bc(snapshot, sources, selected):
    """Keep the weekly check separate from a manually reviewed set of individual records."""
    reviewed = calendar_date.fromisoformat(selected['reviewed']).isoformat()
    rows = selected['rows']
    seen = {row['id'] for row in snapshot['rows']}
    if not rows:
        raise ValueError('No selected B.C. listings')
    for row in rows:
        if (row['source'] != 'bc' or row['id'] in seen or not SLUG.fullmatch(row['id'])
                or not all(row[k].strip() for k in ('name', 'place', 'address', 'postal', 'phone'))
                or not row['materials'] or any(not m.strip() for m in row['materials'])
                or not re.fullmatch(r'https://www[.]return-it[.]ca/locations/[a-z0-9-]+/', row['website'])):
            raise ValueError('Invalid or duplicate B.C. listing')
        seen.add(row['id'])
        row['hours'] = ''
    sources['bc'] = selected['source']
    snapshot['review_dates'] = {key: snapshot['checked_at'][:10] for key in snapshot['source_counts']}
    snapshot['review_dates']['bc'] = reviewed
    snapshot['source_counts']['bc'] = len(rows)
    snapshot['coverage']['bc'] = {'reviewed': reviewed, 'scope': 'Selected Return-It listings, manually reviewed'}
    snapshot['rows'].extend(rows)


def include_reviewed(snapshot, sources, key, selection):
    """Keep reviewed listings and their dates separate from the weekly collector."""
    source = dict(selection['source'])
    reviewed = calendar_date.fromisoformat(selection['reviewed']).isoformat()
    source['reviewed'] = reviewed
    def secure(url):
        parts = urlsplit(url)
        return parts.scheme == 'https' and parts.hostname and not parts.username and not parts.password
    if (key in sources or not SLUG.fullmatch(key) or not selection['rows']
            or not secure(source['url']) or (source.get('rules') and not secure(source['rules']))):
        raise ValueError(f'Invalid reviewed directory {key}')
    seen = {r['id'] for r in snapshot['rows']}
    additions = []
    for raw in selection['rows']:
        row = dict(source=key, postal='', phone='', hours='', website=source['url'])
        row.update(raw)
        materials = selection['common_materials'] + row.pop('additional_materials', [])
        if (row['id'] in seen or not SLUG.fullmatch(row['id']) or row['source'] != key
                or not all(row[k].strip() for k in ('name','address','place'))
                or not materials or len(set(materials)) != len(materials) or any(not m.strip() for m in materials)
                or not secure(row['website']) or urlsplit(row['website']).hostname != urlsplit(source['url']).hostname
                or 'directions' in raw):
            raise ValueError(f"Invalid reviewed listing {row['id']}")
        seen.add(row['id'])
        row['materials'] = materials
        if 'point' in row:
            lat, lon = row.pop('point')
            if not (41 <= lat <= 84 and -141 <= lon <= -52):
                raise ValueError(f"Invalid map point {row['id']}")
            row['directions'] = f'https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}'
        additions.append(row)
    sources[key] = source
    snapshot['rows'].extend(additions)
    snapshot['review_dates'][key] = reviewed
    snapshot['source_counts'][key] = len(additions)
    snapshot['coverage'][key] = dict(reviewed=reviewed, scope=source['attribution'])


def build(root=ROOT):
    tool = metadata(root)
    settings = json.loads((root / 'config/search.json').read_text())
    sources = json.loads((root / 'config/sources.json').read_text())
    snapshot = json.loads((root / 'web/data/depots.json').read_text())
    # Keep existing monitoring fields scoped to the three weekly inputs.
    status = {'checked_at': snapshot['checked_at'], 'location_count': len(snapshot['rows']),
              'source_counts': dict(snapshot['source_counts']), 'coverage': dict(snapshot['coverage'])}
    include_bc(snapshot, sources, json.loads((root / 'config/bc.json').read_text()))
    for path in sorted((root/'config/reviewed').glob('*.json')):
        include_reviewed(snapshot, sources, path.stem, json.loads(path.read_text()))
    status['manual'] = {k: dict(snapshot['coverage'][k], location_count=snapshot['source_counts'][k])
                        for k in snapshot['source_counts'] if k not in status['source_counts']}
    status['searchable_count'] = len(snapshot['rows'])
    if not isinstance(settings['chart_limit'], int) or settings['chart_limit'] < 1:
        raise ValueError('Use a positive chart limit')
    output = root / 'dist'
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / 'site'
        shutil.copytree(root / 'web', stage)
        settings['examples'] = [ex for ex in settings['examples'] if ex['source'] in snapshot['source_counts']]
        guides = guide_links(settings['examples'], './results/')
        checked = snapshot['checked_at']
        mb, cal = (snapshot['source_counts'][s] for s in ['manitoba', 'calgary'])
        coverage = f'<p>Directory check: <time>{checked[:10]}</time>. Manitoba lists {mb:,} depot records marked active, with material flags for each site. The directory check date describes when CoolCode retrieved the provincial file. Calgary lists {cal} household community depots with available street addresses. The same citywide bin rules apply to all {cal}. For Eco Centre addresses, fees and hours, use the City’s directory.</p>'
        ns = snapshot['source_counts'].get('nova-scotia', 0)
        if ns:
            stats = snapshot['coverage']['nova-scotia']
            excluded = stats["explicitly_closed"]
            closed_label = "listing" if excluded == 1 else "listings"
            coverage += (f'<p>Divert NS lists {ns} searchable Enviro-Depots across Nova Scotia, including '
                         f'{stats["mobile_listings"]} mobile stops. The search excludes {excluded} {closed_label} '
                         'explicitly marked closed. Each card uses the individual depot’s published material list '
                         'and map point. Confirm hours or mobile dates at the linked depot before travelling.</p>')
        coverage += (f'<p>B.C. includes {snapshot["source_counts"]["bc"]} selected Lower Mainland Return-It listings '
                     f'manually reviewed on <time>{snapshot["review_dates"]["bc"]}</time>. These have a separate review date '
                     'from the weekly directories. Use Return-It for full provincial coverage. The download gives each '
                     'directory’s date in <code>review_dates</code>. The <code>checked_at</code> field covers weekly sources only.</p>')
        coverage += '<h3>Directories and review dates</h3><p>The selections below include city and program directories. A review date records when the source was checked. Check current closures and eligibility with the operator.</p>'
        coverage += '<ul>' + ''.join('<li>' + linked(s['url'], s['title']) + ' · ' + snapshot['review_dates'][key] + (' (manual review)' if key in status['manual'] else ' (weekly source)') + ' · ' + source_credit(s) + '</li>' for key,s in sources.items() if key in snapshot['source_counts']) + '</ul>'
        datasets = [{'@type':'Dataset','@id':s['url']+'#dataset','name':s['title']+' recycling depot listings',
                     'description':tool['data_info']['detail'],'url':s['url'],'creator':{'@type':'Organization','name':'Encorp Pacific (Canada)' if key == 'bc' else s['title']},
                     **({'license':s['license']} if s.get('license') else {})} for key, s in sources.items() if key in snapshot['source_counts']]
        page = (stage / 'index.html').read_text()
        page = page.replace('<!--guides-->', guides).replace('<!--total-->', f"{len(snapshot['rows']):,}").replace('<!--coverage-->', coverage)
        (stage / 'index.html').write_text(render_page(page, tool, './', datasets))
        for row in snapshot['rows']:
            href = contact_href(row.get('phone'))
            if href:
                row['contact_href'] = href
        data = stage / 'data'
        (data / 'status.json').write_text(json.dumps(status,ensure_ascii=False)+'\n')
        (data / 'depots.json').write_text(json.dumps(dict(snapshot, search=settings, sources={key: {name: source[name] for name in ('title', 'url', 'license', 'attribution', 'search_terms', 'reviewed', 'rules') if name in source} for key, source in sources.items()}), ensure_ascii=False, separators=(',', ':'))+'\n')
        routes = write_guides(stage, snapshot, settings, sources)
        (stage / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://coolcode.ca/depotfinder/{p}</loc></url>' for p in routes) + '</urlset>\n')
        (stage / '.nojekyll').touch()
        # Apply the project mark after generating nested directories and reports.
        for document in stage.rglob("*.html"):
            html = document.read_text(encoding="utf-8")
            prefix = "../" * len(document.parent.relative_to(stage).parts) or "./"
            html = re.sub(r'<link\b[^>]*\brel=["\']icon["\'][^>]*>', "", html, flags=re.I)
            links = (f'<link rel="icon" type="image/svg+xml" href="{prefix}tool-mark.svg">'
                     f'<link rel="stylesheet" href="{prefix}identity.css">')
            if document == stage / "index.html":
                links += '<link rel="stylesheet" href="./landing.css">'
            document.write_text(html.replace("</head>", links + "</head>", 1), encoding="utf-8")
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f"Built {len(routes)} public pages and {len(snapshot['rows']):,} depot listings.")


if __name__ == '__main__':
    build()
