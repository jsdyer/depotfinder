import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build import build, contact_href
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
