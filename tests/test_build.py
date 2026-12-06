import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build import build, contact_href, include_reviewed
from refresh import CalgaryDirectory, features, manitoba, web_link


class DepotTests(unittest.TestCase):
    def test_contact_links_preserve_ambiguous_text(self):
        self.assertEqual(contact_href('info@example.ca'), 'mailto:info@example.ca')
        self.assertEqual(contact_href('(902) 555-0111'), 'tel:+19025550111')
        self.assertEqual(contact_href('1-800-555-0111'), 'tel:+18005550111')
        self.assertEqual(contact_href('311'), 'tel:311')
        for value in [None, '204-555-01', '204-555-0101 / 204-555-0102', 'info@example.ca?subject=x']:
            self.assertEqual(contact_href(value), '')

    def test_flags_and_unsafe_links(self):
        source = {'materials': {'Proposed_material': 'New material', 'lead_acid': 'Lead-acid batteries'}}
        row = {'loc_ID': 123, 'is_active': 'Yes', 'location_name': 'Example', 'City': 'Town',
               'address': '10 Street', 'Postal_Code': 'R0A', 'phone': None, 'hours': None,
               'website': 'javascript:alert(1)', 'Proposed_material': 'New material', 'lead_acid': None}
        with patch('refresh.features', return_value=[row]):
            rows, _ = manitoba(source)
        self.assertEqual(rows[0]['materials'], ['New material'])
        self.assertEqual(rows[0]['website'], '')
        self.assertFalse(web_link('https://u:p@example.com/'))

    def test_directory_excludes_eco_centres_and_outside_content(self):
        parser = CalgaryDirectory()
        parser.feed('<p><b>Not a depot</b><a href="https://goo.gl/a">A</a></p><h3 id="northwestdepots">NW depots</h3>'
                    '<p><b>New location</b><br><a href="https://goo.gl/maps/123">25 Main St</a></p>'
                    '<p><b>Eco Centre</b><a href="/hours">here</a></p>')
        self.assertEqual([r['name'] for r in parser.locations], ['New location'])

    def test_reject_incomplete_arcgis_page(self):
        with patch('refresh.arc', side_effect=[{'objectIdFieldName': 'id', 'objectIds': [1,2]}, {'features':[{'attributes':{'id':1}}]}]):
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                features({'layer':'url'}, '1=1')

    def test_public_examples(self):
        build()
        data = json.loads((ROOT/'dist/data/status.json').read_text())
        self.assertEqual(sum(data['source_counts'].values()), data['location_count'])
        locs = [e.text for e in ElementTree.parse(ROOT/'dist/sitemap.xml').iter() if e.tag.endswith('}loc')]
        for example in json.loads((ROOT/'config/search.json').read_text())['examples']:
            route = 'results/' + example['slug'] + '/'
            self.assertIn('https://coolcode.ca/depotfinder/'+route, locs)
            self.assertIn('matching listings', (ROOT/'dist'/route/'index.html').read_text())

class SelectionTests(unittest.TestCase):
    def test_regional_materials_dates_and_exclusions(self):
        build()
        data=json.loads((ROOT/'dist/data/depots.json').read_text())
        status=json.loads((ROOT/'dist/data/status.json').read_text())
        for key in ('sk','nb','nl','pe','toronto','montreal','quebec-city'):
            self.assertEqual(data['review_dates'][key],status['manual'][key]['reviewed'])
            self.assertNotIn(key,status['source_counts'])
            self.assertTrue(any(r['source']==key for r in data['rows']))
        by_name={r['name']:r for r in data['rows']}
        self.assertNotIn('Electronics',by_name['Dufferin (North York) Drop-Off Depot']['materials'])
        self.assertIn('Electronics',by_name['Commissioners Drop-Off Depot']['materials'])
        self.assertNotIn('Paint',by_name['Badger Green Depot']['materials'])
        self.assertIn('Paint',by_name['Corner Brook Green Depot']['materials'])
        self.assertNotIn('SARCAN Lanigan',by_name)
        self.assertTrue(by_name['Écocentre LaSalle']['website'].startswith('https://montreal.ca/en/places/'))
        self.assertTrue(by_name['Best Metals']['directions'].startswith('https://www.openstreetmap.org/'))

    def test_reviewed_link_and_coordinate_checks(self):
        for override in ({'website':'javascript:alert(1)'},{'website':'https://example.com/'},{'point':[0,0]}):
            d=json.loads((ROOT/'config/reviewed/nb.json').read_text())
            d['rows'][0].update(override)
            with self.assertRaises(ValueError):
                include_reviewed({'rows':[]},{},'nb',d)

    def test_bc_edition_is_independent_and_guide_uses_both_labels(self):
        build()
        data = json.loads((ROOT/'dist/data/depots.json').read_text())
        status = json.loads((ROOT/'dist/data/status.json').read_text())
        bc = [r for r in data['rows'] if r['source'] == 'bc']
        self.assertEqual(status['manual']['bc']['location_count'], len(bc))
        self.assertEqual(status['searchable_count'], len(data['rows']))
        self.assertEqual(status['location_count'] + sum(r['location_count'] for r in status['manual'].values()), len(data['rows']))
        guide = (ROOT/'dist/results/langley-electronics-and-paint/index.html').read_text()
        self.assertIn(data['review_dates']['bc'], guide)
        for row in bc:
            match = row['place'] == 'Langley' and {'Electronics', 'Paint'} <= set(row['materials'])
            self.assertEqual(row['website'] in guide, match)
        ns = (ROOT/'dist/results/nova-scotia-electronics-and-paint/index.html').read_text()
        self.assertIn(data['checked_at'][:10], ns)
        for row in data['rows']:
            if row['source'] == 'nova-scotia':
                self.assertEqual(('href="'+row['website']+'"') in ns,
                                 {'Electronics','Used paint'} <= set(row['materials']))

    def test_can_extend_manual_selection_but_reject_duplicate_ids_and_untrusted_links(self):
        from build import include_bc
        selected = json.loads((ROOT/'config/bc.json').read_text())
        row = dict(selected['rows'][0], id='bc-new-site', website='https://www.return-it.ca/locations/new-site/')
        selected['rows'].append(row)
        def merge():
            snapshot = {'source_counts':{}, 'checked_at':'2025-01-01', 'rows':[], 'coverage':{}}
            include_bc(snapshot, {}, selected)
            return snapshot
        self.assertIn(row, merge()['rows'])
        row['website'] = 'https://example.org/'
        with self.assertRaises(ValueError):
            merge()
        row.update(selected['rows'][0])
        with self.assertRaises(ValueError):
            merge()
