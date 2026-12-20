"""Verify broad candidate matching without claiming vehicle identity."""
import unittest
import pandas as pd
from car_data.duplicate_mileage_audit import find_mileage_candidates


class MileageCandidateTests(unittest.TestCase):
    def test_includes_round_near_and_same_source_but_excludes_missing(self):
        def row(id_, km, source='a', location='Hà Nội'):
            return {'observation_id': id_, 'source': source, 'title': 'car', 'url': id_,
                    'brand': 'Toyota', 'model': 'Vios', 'year': 2020, 'location': location,
                    'fuel': 'xăng', 'transmission': 'sàn', 'price': 1, 'mileage_for_analysis': km}
        d = pd.DataFrame([row('a', 50000), row('b', 50000), row('c', 50500, 'b'),
                          row('d', 51001), row('e', None), row('f', 50000, location='')])
        pairs, valid = find_mileage_candidates(d)
        found = {(x.observation_id_a, x.observation_id_b): x.match_type for x in pairs.itertuples()}
        self.assertEqual(found[('a', 'b')], 'same_mileage_rounded_1000')
        self.assertEqual(found[('a', 'c')], 'near_mileage')
        self.assertNotIn(('a', 'd'), found)
        self.assertEqual(int(valid.sum()), 4)

    def test_exact_nonrounded_and_conflict_are_retained(self):
        d = pd.DataFrame([{'observation_id': k, 'source': k, 'title': 'x', 'url': k,
            'brand': 'Ford', 'model': 'Ranger', 'year': 2021, 'location': 'Huế',
            'fuel': fuel, 'transmission': 'auto', 'price': 1, 'mileage_for_analysis': 12345}
            for k, fuel in [('a', 'xăng'), ('b', 'dầu')]])
        pairs, _ = find_mileage_candidates(d)
        self.assertEqual(pairs.iloc[0].match_type, 'same_mileage_nonrounded')
        self.assertTrue(pairs.iloc[0].fuel_conflict)


if __name__ == '__main__':
    unittest.main()
