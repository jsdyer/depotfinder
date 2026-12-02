"""Read the factual address, point and material fields from Divert NS's depot cards."""
from html.parser import HTMLParser
import math
import re
from urllib.parse import urlencode


def clean(text):
    return ' '.join(text.split())


class DepotDirectory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depots = []
        self.current = None
        self.field = None
        self.depth = 0
        self.abbreviated = False
        self.complete = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get('class', '').split())
        if 'pager__item--next' in classes or 'next' in (attrs.get('rel') or '').split():
            self.abbreviated = True
        if tag == 'article' and {'node--type-depot', 'node--view-list'} <= classes:
            if self.current is not None:
                raise ValueError('Unfinished Nova Scotia depot card')
            self.current = {'attrs':attrs, 'materials':[], 'name':'', 'address':''}
            return
        if self.current is None:
            return
        field = next((name for marker, name in (
            ('field--name-title','name'), ('node__address','address'), ('term__name','materials')
        ) if marker in classes), None)
        if field:
            self.field = (tag, field, [])
            self.depth = 1
        elif self.field and tag == self.field[0]:
            self.depth += 1

    def handle_data(self, data):
        if self.field:
            self.field[2].append(data)

    def handle_endtag(self, tag):
        if tag == 'html':
            self.complete = True
        if not self.current:
            return
        if self.field and self.field[0] == tag:
            self.depth -= 1
            if self.depth == 0:
                _, field, parts = self.field
                value = clean(' '.join(parts))
                if field == 'materials':
                    self.current[field].append(value)
                else:
                    self.current[field] = value
                self.field = None
        if tag == 'article':
            self.depots.append(self.current)
            self.current = None


def parse_directory(text, source):
    parser = DepotDirectory()
    parser.feed(text)
    parser.close()
    if not parser.depots or parser.current or parser.abbreviated or not parser.complete:
        raise ValueError('Incomplete or paginated Divert NS directory')
    rows, closed, seen = [], [], set()
    for card in parser.depots:
        attrs = card['attrs']
        node = attrs['data-id']
        if not node.isdecimal() or attrs.get('about') != '/node/' + node or node in seen:
            raise ValueError('Unexpected or duplicate Divert NS location identifier')
        seen.add(node)
        hours = clean(attrs.get('data-hours',''))
        if re.match(r'^(?:(?:temporarily|permanently) closed\b|closed (?:until further notice|indefinitely|for renovations)\b|closed[.!]?$)', hours, re.I):
            closed.append(node)
            continue
        # The template separates its street and city fields with a spaced comma.
        # Punctuation inside street names ("11470, Hwy #7") stays in the street field.
        parts = re.split(r'\s+,\s*', card['address'], maxsplit=1)
        if len(parts) != 2 or not parts[0] or not card['name'] or not card['materials'] or not all(card['materials']):
            raise ValueError('Divert NS card lost its address or material labels')
        street, place = parts
        postal = ''
        code = re.search(r'\b([A-Z]\d[A-Z])\s?(\d[A-Z]\d)$', place, re.I)
        if code:
            postal = (code.group(1) + ' ' + code.group(2)).upper()
            place = place[:code.start()].strip()
        lat, lon = float(attrs['data-lat']), float(attrs['data-lng'])
        if not math.isfinite(lat) or not math.isfinite(lon) or not (43 <= lat <= 48 and -67 <= lon <= -59):
            raise ValueError('Unexpected Nova Scotia map coordinates')
        programs = [term for term in card['materials'] if term in source['program_labels']]
        materials = [source['materials'].get(term, term) for term in card['materials'] if term not in programs]
        rows.append({'id':'ns-' + node, 'source':'nova-scotia', 'name':card['name'], 'address':street,
                     'place':place, 'postal':postal, 'phone':clean(attrs.get('data-phone','')), 'hours':'',
                     'website':'https://divertns.ca/node/' + node, 'materials':sorted(set(materials)),
                     'programs':programs, 'mobile':'mobile depot' in card['name'].casefold(),
                     'latitude':lat, 'longitude':lon,
                     'directions':'https://www.openstreetmap.org/?' + urlencode({'mlat':lat,'mlon':lon}) + f'#map=17/{lat}/{lon}'})
    if not rows:
        raise ValueError('Divert NS returned no searchable depot records')
    return rows, {'directory_rows':len(seen), 'explicitly_closed':len(closed), 'closed_source_ids':sorted(closed),
                  'mobile_listings':sum(row['mobile'] for row in rows)}
