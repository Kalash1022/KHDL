"""Generate broad, explicitly unverified mileage-based duplicate candidates.

This is a review aid, not a vehicle identity or deduplication algorithm.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from car_data.data import sha256_file
from car_data.modeling import candidate_groups, load_data, write_json

BLOCK = ['brand', 'model', 'year', 'location']
FIELDS = ['observation_id', 'source', 'title', 'url', 'price', 'fuel', 'transmission', 'mileage_for_analysis']


def find_mileage_candidates(data):
    """Find pairs in same exact vehicle/year/location block with close odometer.

    The thresholds are a high-recall heuristic, not a proof of a match.
    Data without a positive mileage or complete blocking key cannot be compared.
    """
    source = data.copy()
    for col in ['brand', 'model', 'location']:
        source[col] = source[col].fillna('').astype(str).str.strip().str.casefold()
    for col in ['year', 'mileage_for_analysis']:
        source[col] = pd.to_numeric(source[col], errors='coerce')
    valid = source[BLOCK].notna().all(axis=1) & (source.mileage_for_analysis > 0)
    for col in ['brand', 'model', 'location']:
        valid &= ~source[col].isin(['', '__missing__'])
    source = source.loc[valid, BLOCK + FIELDS].copy()
    pairs = source.merge(source, on=BLOCK, suffixes=('_a', '_b'))
    pairs = pairs.loc[pairs.observation_id_a < pairs.observation_id_b].copy()
    delta = (pairs.mileage_for_analysis_a - pairs.mileage_for_analysis_b).abs()
    lower = pairs[['mileage_for_analysis_a', 'mileage_for_analysis_b']].min(axis=1)
    exact = delta.eq(0)
    near = delta.gt(0) & delta.le(1000) & delta.le(lower * 0.03)
    pairs = pairs.loc[exact | near].copy()
    delta = delta.loc[pairs.index]
    pairs['mileage_difference_km'] = delta
    pairs['match_type'] = 'near_mileage'
    pairs.loc[delta.eq(0), 'match_type'] = 'same_mileage_rounded_1000'
    pairs.loc[delta.eq(0) & pairs.mileage_for_analysis_a.mod(1000).ne(0), 'match_type'] = 'same_mileage_nonrounded'
    for col in ['fuel', 'transmission']:
        a = pairs[col + '_a'].fillna('').astype(str).str.strip().str.casefold()
        b = pairs[col + '_b'].fillna('').astype(str).str.strip().str.casefold()
        pairs[col + '_conflict'] = (a.ne('') & b.ne('') & a.ne(b))
    return pairs, valid


def run(data_dir, dataset_id):
    data, manifest = load_data(data_dir, dataset_id)
    pairs, valid = find_mileage_candidates(data)
    groups, _ = candidate_groups(data)
    group_lookup = dict(zip(data.observation_id, groups))
    pairs['original_candidate_group_a'] = pairs.observation_id_a.map(group_lookup)
    pairs['original_candidate_group_b'] = pairs.observation_id_b.map(group_lookup)
    pairs['same_original_candidate_group'] = (
        pairs.original_candidate_group_a.str.startswith('candidate_') &
        pairs.original_candidate_group_a.eq(pairs.original_candidate_group_b))
    split_file = Path(data_dir) / 'analysis' / dataset_id / 'modeling' / 'split.json'
    if split_file.exists():
        split = json.loads(split_file.read_text(encoding='utf-8'))
        labels = {obs: part for part in ['train', 'test'] for obs in split[part]}
        pairs['split_a'] = pairs.observation_id_a.map(labels).fillna('unknown')
        pairs['split_b'] = pairs.observation_id_b.map(labels).fillna('unknown')
        pairs['crosses_train_test'] = ((pairs.split_a.eq('train') & pairs.split_b.eq('test')) |
                                       (pairs.split_a.eq('test') & pairs.split_b.eq('train')))
    # Avoid publishing the original non-candidate group IDs in an already long table.
    pairs = pairs.drop(columns=['original_candidate_group_a', 'original_candidate_group_b'])
    out = Path(data_dir) / 'analysis' / dataset_id / 'modeling'
    out.mkdir(parents=True, exist_ok=True)
    output_file = out / 'candidate_mileage_all.csv'
    pairs.to_csv(output_file, index=False, encoding='utf-8-sig')
    summary = {
        'dataset_id': dataset_id,
        'observations_sha256': manifest['artifacts']['observations.csv'],
        'rows_total': len(data), 'rows_comparable': int(valid.sum()),
        'rows_not_comparable': int((~valid).sum()), 'pairs': len(pairs),
        'match_type_counts': {str(k): int(v) for k, v in pairs.match_type.value_counts().items()},
        'same_source_pairs': int(pairs.source_a.eq(pairs.source_b).sum()),
        'cross_source_pairs': int(pairs.source_a.ne(pairs.source_b).sum()),
        'rows_in_pairs': len(set(pairs.observation_id_a) | set(pairs.observation_id_b)),
        'pairs_in_original_candidate_group': int(pairs.same_original_candidate_group.sum()),
        'pairs_crossing_train_test': int(pairs.crosses_train_test.sum()) if 'crosses_train_test' in pairs else None,
        'method': 'Same normalized brand/model/year/location; positive mileage equal or within both 1,000 km and 3% of smaller reading; all sources; no price filter.',
        'limitation': 'Every result is an unconfirmed candidate. Common rounded or placeholder odometers, model/location collisions, listing errors and mileage changes create false matches; missing or conflicting fields can hide duplicates.',
    }
    write_json(out / 'candidate_mileage_all_summary.json', summary)
    return summary


def run_excluded(data_dir, dataset_id):
    """Compare archived excluded rows with all rows, without accepting them into the dataset."""
    kept, manifest = load_data(data_dir, dataset_id)
    path = Path(data_dir) / 'datasets' / dataset_id / 'excluded.csv'
    if sha256_file(path) != manifest.get('artifacts', {}).get('excluded.csv'):
        raise ValueError('excluded.csv does not match its dataset manifest')
    excluded = pd.read_csv(path, low_memory=False, dtype={'observation_id': str})
    data = pd.concat([kept, excluded], ignore_index=True)
    if data.observation_id.isna().any() or data.observation_id.duplicated().any():
        raise ValueError('Missing or repeated observation ID across input files')
    pairs, valid = find_mileage_candidates(data)
    rejected = set(excluded.observation_id)
    pairs['status_a'] = pairs.observation_id_a.map(lambda x: 'excluded' if x in rejected else 'retained')
    pairs['status_b'] = pairs.observation_id_b.map(lambda x: 'excluded' if x in rejected else 'retained')
    pairs = pairs.loc[pairs.status_a.eq('excluded') | pairs.status_b.eq('excluded')].copy()
    out = Path(data_dir) / 'analysis' / dataset_id / 'modeling'
    out.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(out / 'candidate_mileage_excluded.csv', index=False, encoding='utf-8-sig')
    summary = {
        'dataset_id': dataset_id, 'observations_sha256': manifest['artifacts']['observations.csv'],
        'excluded_sha256': manifest['artifacts']['excluded.csv'], 'rows_total': len(data),
        'retained_rows': len(kept), 'excluded_rows': len(excluded),
        'comparable_excluded_rows': int(valid.iloc[len(kept):].sum()),
        'excluded_rows_not_comparable': int((~valid.iloc[len(kept):]).sum()),
        'pairs_with_excluded_rows': len(pairs),
        'pairs_excluded_to_retained': int(pairs.status_a.ne(pairs.status_b).sum()),
        'pairs_both_excluded': int((pairs.status_a.eq('excluded') & pairs.status_b.eq('excluded')).sum()),
        'match_type_counts': {str(k): int(v) for k, v in pairs.match_type.value_counts().items()},
        'method': 'Same normalized make/model/year/location; positive mileage equal or within both 1,000 km and 3% of smaller reading.',
        'limitation': 'Unconfirmed candidates only; rows excluded from the dataset stay excluded for their recorded quality or scope reasons.',
    }
    write_json(out / 'candidate_mileage_excluded_summary.json', summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset-id', required=True)
    parser.add_argument('--data-dir', default='data')
    parser.add_argument('--include-excluded', action='store_true',
                        help='Write a separate scan of pairs involving excluded rows')
    args = parser.parse_args()
    result = run_excluded(args.data_dir, args.dataset_id) if args.include_excluded else run(args.data_dir, args.dataset_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
