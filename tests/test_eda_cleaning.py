import csv
import json
from pathlib import Path
import tempfile
import unittest

from car_crawler.pipelines.normalizer import normalize_item
from car_crawler.pipelines.csv_writer import RAW_SCHEMA
from car_data.data import prepare_data, verify_dataset
from car_data.dashboard import load_dataset
from car_data.eda_cleaning import add_mileage_estimates, assess_mileage, add_reference, load_references


class EdaCleaningTests(unittest.TestCase):
    def test_categorical_and_suspicious_engine(self):
        item = normalize_item({'body_type': 'Bán tải / Pickup', 'transmission': 'Số tự động CVT',
                               'description': 'ĐỘNG CƠ 27L'})
        self.assertEqual(item['body_type'], 'pickup')
        self.assertEqual(item['transmission'], 'cvt')
        self.assertIsNone(item['engine_capacity_l'])
        self.assertEqual(item['_description_audit'][0]['action'], 'suspicious')

    def test_high_mileage_depends_on_age_and_preserves_unknown(self):
        self.assertEqual(assess_mileage({'mileage': 500300, 'car_age': 21}), 'observed')
        self.assertEqual(assess_mileage({'mileage': 600000, 'car_age': 3}), 'high_annual_review')
        self.assertEqual(assess_mileage({'mileage': 600000, 'car_age': 1}), 'high_young_review')
        self.assertEqual(assess_mileage({'mileage': 0, 'car_age': 5}), 'zero_unverified')
        self.assertEqual(assess_mileage({'mileage': 10000, 'car_age': 5, 'quality_flags': ['description_conflict_mileage']}), 'conflict')

    def test_low_price_is_flagged_without_rewriting_or_exclusion(self):
        from car_data.data import normalized_record
        raw={'source':'oto','listing_id':'low','url':'https://oto.com.vn/xe-low','year':2020,
             'price':10000000,'mileage':10000,'condition':'used','seats':5,
             'crawl_time':'2026-12-09T00:00:00+07:00'}
        item,_=normalized_record(raw,{'snapshot_id':'run1','source_file':'raw/oto_run1.csv','source_row':2,
                                      'response_file':None,'quality_flags':[]},[],[])
        self.assertEqual(item['price'],10000000)
        self.assertIn('price_low_review',item['quality_flags'])
        self.assertEqual(item['reasons'],[])

    def test_median_requires_matching_group_and_ten_clean_observations(self):
        common = {'brand':'Toyota','model':'Vios','year':2014,'fuel':'gasoline','transmission':'automatic'}
        donors = [{**common, 'mileage':10000+i*1000, 'mileage_status':'observed'} for i in range(10)]
        target = {**common, 'mileage':0, 'mileage_status':'zero_unverified'}
        different = {**common, 'year':2015, 'mileage':None, 'mileage_status':'missing'}
        conflict = {**common, 'mileage':1, 'mileage_status':'conflict'}
        add_mileage_estimates(donors+[target,different,conflict])
        self.assertEqual(target['mileage_estimated'],14500)
        self.assertEqual(target['mileage_estimate_n'],10)
        self.assertEqual(target['mileage'],0)
        self.assertIsNone(different['mileage_estimated'])
        self.assertIsNone(conflict['mileage_estimated'])
        add_mileage_estimates(donors[:9]+[target])
        self.assertIsNone(target['mileage_estimated'])

    def test_reference_requires_exact_variant_year_and_recent_source(self):
        row={'brand':'Toyota','model':'Vios','year':2026,'trim':'E 1.5 MT','crawl_time':'2026-12-09T00:00:00+07:00',
             'price':500000000,'seats':5,'fuel':'gasoline','engine_capacity_l':1.5,'quality_flags':[]}
        add_reference(row,load_references())
        self.assertEqual(row['new_car_reference_price'],458000000)
        self.assertIn('price_above_new_reference',row['quality_flags'])
        for changes in ({'trim':''},{'year':2025},{'crawl_time':'2025-01-01T00:00:00+07:00'}):
            other={**row,**changes,'quality_flags':[]}
            for field in ('new_car_reference_price','new_car_reference_url','new_car_reference_date','new_car_reference_trim'):
                other.pop(field,None)
            add_reference(other,load_references())
            self.assertNotIn('new_car_reference_price',other)

    def test_prepare_exports_auditable_columns_and_dashboard(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'raw'/'oto_run1.csv';source.parent.mkdir(parents=True)
            def raw(i,km,description=''):
                return {'source':'oto','listing_id':str(i),'url':f'https://oto.com.vn/xe-{i}',
                        'title':'Toyota Vios 2014','brand':'Toyota','model':'Vios','year':2014,
                        'price':300000000,'mileage':km,'fuel':'gasoline','transmission':'automatic',
                        'condition':'used','seats':5,'description':description,'crawl_time':'2026-12-09T00:00:00+07:00'}
            entries=[raw(i,10000+i*1000) for i in range(10)]+[raw(10,0),raw(11,100475000,'ODO 10 vạn')]
            with source.open('w',encoding='utf-8',newline='') as f:
                writer=csv.DictWriter(f,RAW_SCHEMA);writer.writeheader()
                for entry in entries:writer.writerow({'source':'oto','raw_json':json.dumps(entry,ensure_ascii=False)})
            original=source.read_bytes();folder=prepare_data(root);verify_dataset(folder)
            self.assertEqual(source.read_bytes(),original)
            data=load_dataset(folder);items={r['listing_id']:r for r in data['rows']}
            self.assertEqual(items['10']['mileage'],0)
            self.assertEqual(items['10']['mileage_status'],'zero_unverified')
            self.assertIsNone(items['10']['mileage_for_analysis'])
            self.assertEqual(items['10']['mileage_estimated'],14500)
            self.assertEqual(items['11']['mileage_description'],100000)
            self.assertEqual(items['11']['mileage_status'],'conflict')
            self.assertEqual(items['11']['mileage_original'],100475000)
            from car_data.eda import explore
            report=explore(folder,root/'analysis')
            mileage=next(item for item in report['numeric_summary'] if item['field']=='mileage')
            self.assertEqual((mileage['present'],mileage['missing']),(10,2))
            self.assertEqual(mileage['median'],14500)


if __name__ == '__main__':
    unittest.main()
