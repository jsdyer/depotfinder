"""Collect complete official feeds and publish one consistent, validated snapshot."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from divert_ns import parse_directory
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def compact(value):
    return ' '.join(str(value or '').replace('\xa0', ' ').split())


def get(url, params=None):
    if params:
        url += '?' + urlencode(params)
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'CoolCode Depot Finder data refresh (coolcode.ca/depotfinder/)'}), timeout=60) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def arc(layer, **params):
    result = json.loads(get(layer + '/query', dict(params, f='json')))
    if 'error' in result:
        raise ValueError(f"ArcGIS query failed: {result['error']}")
    return result


def features(source, where):
    layer = source['layer']
    ids = arc(layer, where=where, returnIdsOnly='true')
    field = ids['objectIdFieldName']
    expected = sorted(set(ids['objectIds']))
    if not expected:
        raise ValueError('Source returned no matching records')
    records = []
    for offset in range(0, len(expected), 1000):
        page = arc(layer, where=where, outFields='*', returnGeometry='false',
                   resultOffset=offset, resultRecordCount=1000, orderByFields=field)
        records.extend(f['attributes'] for f in page['features'])
    if sorted(a[field] for a in records) != expected:
        raise ValueError('Incomplete ArcGIS response; existing snapshot retained')
    return records


def web_link(value):
    value = compact(value)
    if not value or re.search(r'[\s\\]', value):
        return ''
    try:
        parsed = urlsplit(value)
        if parsed.scheme in ('http', 'https') and parsed.hostname and not parsed.username and not parsed.password:
            return value
    except ValueError:
        pass
    return ''


def manitoba(source):
    rows = []
    attributes = features(source, "is_active = 'Yes'")
    for a in attributes:
        if compact(a['is_active']).casefold() != 'yes':
            raise ValueError('Source returned a location outside the active selection')
        materials = [label for field, label in source['materials'].items() if compact(a[field]).lower() not in ('', 'no', 'false', '0')]
        row = {'id': 'mb-' + str(a['loc_ID']), 'source': 'manitoba', 'name': compact(a['location_name']),
               'place': compact(a['City']), 'address': compact(a['address']), 'postal': compact(a['Postal_Code']),
               'phone': compact(a['phone']), 'hours': compact(a['hours']), 'website': web_link(a['website']),
               'materials': sorted(materials)}
        rows.append(row)
    return rows, {'active_rows': len(attributes)}


class CalgaryDirectory(HTMLParser):
    """Read address links inside a named depot paragraph within the official quadrant sections."""
    def __init__(self):
        super().__init__()
        self.section = False
        self.current = None
        self.field = ''
        self.anchor = None
        self.labels = set()
        self.locations = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'h3' and a.get('id', '').endswith('depots'):
            self.section = True
        elif tag == 'h2':
            self.section = False
        if self.section and tag == 'p':
            self.current = {'name': '', 'address': '', 'directions': '', 'tail': ''}
        if self.current is not None and tag in ('strong', 'b'):
            self.field = 'name'
        if tag == 'a':
            self.anchor = [a.get('href', ''), '']
            if self.current is not None and urlsplit(self.anchor[0]).hostname in ('goo.gl', 'maps.app.goo.gl', 'maps.google.com', 'www.google.com'):
                self.field = 'address'
                self.current['directions'] = self.anchor[0]

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor[1] += data
        if self.current is not None:
            self.current[self.field or 'tail'] += data

    def handle_endtag(self, tag):
        if tag == 'a' and self.anchor is not None:
            self.labels.add(compact(self.anchor[1]).casefold())
            self.anchor = None
        if tag in ('strong', 'b', 'a'):
            self.field = ''
        if tag == 'p' and self.current is not None:
            row = {k: compact(v) for k, v in self.current.items()}
            if row['name'] and row['address'] and row['directions']:
                self.locations.append(row)
            self.current = None


def key(label):
    return re.sub(r'[^a-z0-9]', '', label.casefold())


def calgary(source):
    directory = CalgaryDirectory()
    directory.feed(get(source['url']).decode())
    directory.close()
    materials = sorted(m for m in source['materials'] if m.casefold() in directory.labels)
    if 'Paper and cardboard' not in materials:
        raise ValueError('Calgary acceptance guidance changed; review the source')
    published = features(source, "DEPOT_TYPE = 'Community Recycling Depots'")
    layer = {key(a['DEPOT_NAME']): a for a in published}
    names = set()
    rows = []
    for p in directory.locations:
        name = key(p['name'])
        if name in names:
            raise ValueError('Calgary operational directory contains duplicate names')
        names.add(name)
        hours = re.search(r'\bHours:\s*(.+)', p['tail'], flags=re.I)
        a = layer.get(name)
        rows.append({'id': 'yyc-' + name, 'source': 'calgary', 'name': p['name'], 'place': 'Calgary',
                     'address': p['address'], 'postal': '', 'phone': '', 'hours': hours.group(1) if hours else '',
                     'website': source['url'], 'directions': p['directions'], 'materials': materials,
                     'city_layer': bool(a)})
    if not rows or not (names & layer.keys()):
        raise ValueError('Could not reconcile Calgary’s operating directory and GIS layer')
    return rows, {'gis_rows': len(published), 'both_sources': len(names & layer.keys()),
                  'directory_only': sorted(p['name'] for p in directory.locations if key(p['name']) not in layer),
                  'gis_only': sorted(a['DEPOT_NAME'] for n,a in layer.items() if n not in names)}


def nova_scotia(source):
    return parse_directory(get(source['url']).decode('utf-8'), source)


def validate(rows):
    if not rows or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Empty or duplicate listings')
    if not all(r['name'] and r['address'] for r in rows):
        raise ValueError('Missing location name or address')


def refresh():
    config = json.loads((ROOT / 'config/sources.json').read_text())
    groups = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {s: pool.submit(fn, config[s]) for s,fn in [('manitoba', manitoba), ('calgary', calgary), ('nova-scotia', nova_scotia)]}
        for source, job in jobs.items():
            rows, stats = job.result()
            validate(rows)
            groups.append((source, rows, stats))
    snapshot = {'checked_at': datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z'),
                'source_counts': {}, 'coverage': {}, 'rows': []}
    for source, rows, stats in groups:
        snapshot['source_counts'][source] = len(rows)
        snapshot['coverage'][source] = stats
        snapshot['rows'].extend(rows)
    snapshot['rows'].sort(key=lambda r: (r['source'], r['place'].casefold(), r['name'].casefold(), r['id']))
    directory = ROOT / 'web/data'
    with tempfile.NamedTemporaryFile('w', dir=directory, delete=False, encoding='utf-8') as tmp:
        json.dump(snapshot, tmp, ensure_ascii=False, separators=(',', ':'))
        tmp.write('\n')
    Path(tmp.name).replace(directory / 'depots.json')
    print(snapshot['checked_at'], snapshot['source_counts'], snapshot['coverage'])


if __name__ == '__main__':
    refresh()
