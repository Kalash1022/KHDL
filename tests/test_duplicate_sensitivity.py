"""Tests for split isolation and conservative use of reviewed evidence."""
import unittest

import pandas as pd

from car_data.duplicate_sensitivity import build_groups, fixed_holdout_split
from car_data.modeling import make_split


class DuplicateSensitivityTests(unittest.TestCase):
    def fixture(self):
        rows = []
        for i in range(30):
            rows.append({'observation_id': f'id{i:02}', 'group_id': f'source{i:02}',
                         'source': 'bonbanh', 'brand': 'Toyota', 'model': f'model{i}',
                         'year': 2020, 'fuel': 'gasoline', 'location': 'Hanoi',
                         'mileage_for_analysis': 12001+i})
        # Original cross-source grouping connects 0 and 1.
        rows[1].update({'source':'oto', 'model':rows[0]['model'],
                        'mileage_for_analysis':rows[0]['mileage_for_analysis']})
        pairs = pd.DataFrame([
            {'observation_id_a':'id01','observation_id_b':'id02',
             'review_label':'bien_so_trung_trong_mo_ta'},
            {'observation_id_a':'id02','observation_id_b':'id03',
             'review_label':'chua_du_bang_chung'},
        ])
        return pd.DataFrame(rows), pairs

    def test_transitive_group_and_unverified_edge(self):
        data, pairs = self.fixture()
        groups, chosen = build_groups(data, pairs)
        self.assertEqual(len(chosen), 1)
        self.assertEqual(groups.iloc[0], groups.iloc[1])
        self.assertEqual(groups.iloc[1], groups.iloc[2])
        self.assertNotEqual(groups.iloc[2], groups.iloc[3])
        train, test, folds = make_split(data, groups)
        self.assertFalse(set(groups.iloc[train]) & set(groups.iloc[test]))
        for fit, val in folds:
            self.assertFalse(set(groups.iloc[train].iloc[fit]) & set(groups.iloc[train].iloc[val]))

    def test_fixed_holdout_removes_all_transitively_linked_train_rows(self):
        data, pairs = self.fixture()
        groups, _ = build_groups(data, pairs)
        old = {'test':['id02','id03'], 'train':[f'id{i:02}' for i in range(30) if i not in (2,3)]}
        keep, test, removed = fixed_holdout_split(data, groups, old)
        self.assertEqual(set(data.loc[removed,'observation_id']), {'id00','id01'})
        self.assertEqual(set(data.loc[test,'observation_id']), {'id02','id03'})
        self.assertFalse(set(groups[keep]) & set(groups[test]))

    def test_unknown_pair_and_bad_split_are_rejected(self):
        data, pairs = self.fixture()
        pairs.loc[0, 'observation_id_b'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'Invalid observation'):
            build_groups(data, pairs)
        data, pairs = self.fixture()
        groups, _ = build_groups(data, pairs)
        with self.assertRaisesRegex(ValueError, 'partition'):
            fixed_holdout_split(data, groups, {'train':['id00'], 'test':['id00']})


if __name__ == '__main__':
    unittest.main()
