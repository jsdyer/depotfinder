import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from divert_ns import parse_directory

SOURCE = json.loads((ROOT/'config/sources.json').read_text())['nova-scotia']


def card(node, hours, terms, address='11470, Hwy #7 , Lake Charlotte B0J 1Y0'):
    labels = ''.join(f'<div class="term__name">{term}</div>' for term in terms)
    return (f'<article class="node--type-depot node--view-list" about="/node/{node}" data-id="{node}" '
            f'data-lat="44.7675" data-lng="-62.9507" data-hours="{hours}" data-phone="902-555-0100">'
            '<span class="field--name-title">Test Depot</span>'
            f'<div class="node__address">{address}</div>{labels}</article>')


class DivertNSTests(unittest.TestCase):
    def parse(self,*cards):
        return parse_directory('<html><body>'+''.join(cards)+'</body></html>',SOURCE)

    def test_per_depot_materials_and_geometry(self):
        rows, counts = self.parse(card('1','Closed Wednesday',['Used Paint','Light Recycling','A new material']),
                                  card('2','Closed',['Electronics']))
        self.assertEqual(counts['directory_rows'],2)
        self.assertEqual(counts['closed_source_ids'],['2'])
        row, = rows
        self.assertEqual(row['materials'],['A new material','Used paint'])
        self.assertEqual(row['programs'],['Light Recycling'])
        self.assertEqual((row['address'],row['place'],row['postal']),('11470, Hwy #7','Lake Charlotte','B0J 1Y0'))
        self.assertEqual(row['website'],'https://divertns.ca/node/1')
        self.assertIn('mlat=44.7675',row['directions'])

    def test_missing_parts_duplicates_and_partial_or_paginated_directory_fail(self):
        sample=card('1','', ['Electronics'])
        with self.assertRaises(ValueError): self.parse(sample,sample)
        with self.assertRaises(ValueError): self.parse(sample.replace('44.7675','4.0'))
        with self.assertRaises(ValueError): self.parse(card('1','',[]))
        with self.assertRaises(ValueError): self.parse(sample,'<a rel="next">Next</a>')
        with self.assertRaises(ValueError): parse_directory('<html>'+sample,SOURCE)
