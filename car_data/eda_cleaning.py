"""Auditable EDA quality checks and separate mileage estimates."""
from collections import defaultdict
from datetime import date
import csv
from pathlib import Path
from statistics import median

from car_crawler.utils.text import fold

MIN_GROUP_SIZE = 10
HIGH_ANNUAL_KM = 100_000
HIGH_TOTAL_KM = 500_000
REFERENCE_PATH = Path(__file__).resolve().parent / 'reference' / 'new_car_specs.csv'


def assess_mileage(item):
    value, age = item.get('mileage'), item.get('car_age')
    if value is None:
        return 'missing'
    if value == 0:
        return 'zero_unverified'
    if 'description_conflict_mileage' in item.get('quality_flags', []):
        return 'conflict'
    if age is None or age < 2:
        return 'high_young_review' if value >= HIGH_TOTAL_KM else 'observed_young'
    if value / age > HIGH_ANNUAL_KM:
        return 'high_annual_review'
    if value < 1000:
        return 'low_review'
    return 'observed'


def group_key(item):
    fields = ('brand', 'model', 'year', 'fuel', 'transmission')
    if any(item.get(field) in (None, '') for field in fields):
        return None
    return tuple(fold(item[field]) for field in fields)


def add_mileage_estimates(rows):
    groups = defaultdict(list)
    for row in rows:
        key = group_key(row)
        if key and row.get('mileage_status') == 'observed':
            groups[key].append(row['mileage'])
    for row in rows:
        row['mileage_estimated'] = None
        row['mileage_estimate_n'] = None
        row['mileage_estimate_method'] = None
        if row.get('mileage_status') not in ('missing', 'zero_unverified'):
            continue
        values = groups.get(group_key(row), [])
        if len(values) >= MIN_GROUP_SIZE:
            row['mileage_estimated'] = median(values)
            row['mileage_estimate_n'] = len(values)
            row['mileage_estimate_method'] = 'median_brand_model_year_fuel_transmission'


def load_references():
    with REFERENCE_PATH.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def reference_for(item, references):
    """Only exact normalized variant/year matches, near the dated publication."""
    trim = fold(item.get('trim'))
    observed = str(item.get('crawl_time') or '')[:10]
    try:
        observed_date = date.fromisoformat(observed)
    except ValueError:
        return None
    for ref in references:
        if (fold(item.get('brand')) != fold(ref['brand']) or fold(item.get('model')) != fold(ref['model'])
                or str(item.get('year')) != ref['year'] or trim != fold(ref['trim'])
                or abs((observed_date-date.fromisoformat(ref['reference_date'])).days) > 30):
            continue
        return ref
    return None


def add_reference(item, references):
    ref = reference_for(item, references)
    if not ref:
        return
    item['new_car_reference_price'] = int(ref['price_vnd'])
    item['new_car_reference_date'] = ref['reference_date']
    item['new_car_reference_url'] = ref['url']
    item['new_car_reference_trim'] = ref['trim']
    if item.get('price') and item['price'] > item['new_car_reference_price']:
        item['quality_flags'].append('price_above_new_reference')
    if item.get('seats') is not None and item['seats'] != int(ref['seats']):
        item['quality_flags'].append('seats_conflict_reference')
    if item.get('fuel') and item['fuel'] != ref['fuel']:
        item['quality_flags'].append('fuel_conflict_reference')
    if item.get('engine_capacity_l') is not None and abs(item['engine_capacity_l']-float(ref['engine_capacity_l'])) > .1:
        item['quality_flags'].append('engine_conflict_reference')
