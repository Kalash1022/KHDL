import http.client
import json
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from car_data.data import sha256_file
from car_data.dashboard import DashboardHandler, _filtered_model_comparison_report, _filtered_research_report, _mileage_median_model


class MedianDashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name) / 'data'
        self.site = Path(self.tmp.name) / 'site'
        self.site.mkdir()
        self.dataset_id = 'used-cars-v1-fixture'
        dataset = self.data / 'datasets' / self.dataset_id
        dataset.mkdir(parents=True)
        (dataset / 'observations.csv').write_text('id\na\n', encoding='utf8')
        digest = sha256_file(dataset / 'observations.csv')
        (dataset / 'manifest.json').write_text(json.dumps({'dataset_id': self.dataset_id,
            'artifacts': {'observations.csv': digest}}), encoding='utf8')
        self.analysis = self.data / 'analysis' / self.dataset_id
        split = self.analysis / 'duplicate_group_sensitivity' / '20261220T151559_563401Z'
        split.mkdir(parents=True)
        (split / 'split.json').write_text('split', encoding='utf8')
        (split / 'group_membership.csv').write_text('groups', encoding='utf8')
        policy = self.analysis / 'price_policy_versions' / 'policy'
        policy.mkdir(parents=True)
        (policy / 'exclusions.csv').write_text('excluded', encoding='utf8')
        self.run_id = '20261221T135513_020152Z'
        self.run = self.analysis / 'mileage_median_models' / self.run_id
        self.run.mkdir(parents=True)
        (self.run / 'model.joblib').write_bytes(b'verified median model')
        self.info = {'dataset_id': self.dataset_id, 'dataset_sha256': digest,
                     'model_sha256': sha256_file(self.run / 'model.joblib'),
                     'split_sha256': sha256_file(split / 'split.json'),
                     'membership_sha256': sha256_file(split / 'group_membership.csv'),
                     'price_exclusions_sha256': sha256_file(policy / 'exclusions.csv'),
                     'strategy': 'HistGradientBoosting, train median and missing indicator; log(price)',
                     'training_mileage_median_km': 65000, 'train_rows': 100, 'test_rows': 20,
                     'excluded_train': 3, 'excluded_test': 1, 'cv_mean_mae_million_vnd': 10.0,
                     'exploratory_test': {'all': {'mae_million_vnd': 11.0, 'mape_pct': 12.0}}}
        (self.run / 'results.json').write_text(json.dumps(self.info), encoding='utf8')
        original = self.analysis / 'modeling'
        original.mkdir(parents=True)
        (original / 'model.joblib').write_bytes(b'original model')
        (original / 'results.json').write_text(json.dumps({'metadata': {
            'model_sha256': sha256_file(original / 'model.joblib')}}), encoding='utf8')

    def test_availability_validates_dataset_and_model_hash(self):
        model, info = _mileage_median_model(self.data, self.dataset_id)
        self.assertEqual(model, self.run / 'model.joblib')
        self.assertEqual(info['training_mileage_median_km'], 65000)
        self.assertIsNone(_mileage_median_model(self.data, '../unsafe'))
        self.assertIsNone(_mileage_median_model(self.data, self.dataset_id, '../unsafe'))
        (self.run / 'model.joblib').write_bytes(b'changed')
        self.assertIsNone(_mileage_median_model(self.data, self.dataset_id))

    def test_api_selects_verified_model_and_rejects_stale_version(self):
        jobs = SimpleNamespace(data_dir=self.data, token='fixture-token',
                               start=lambda _: None, stop=lambda _: None, prepare=lambda _: None)
        handler = partial(DashboardHandler, directory=str(self.site), jobs=jobs)
        with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            def request(method, path, body=None):
                conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                headers = {'Content-Type': 'application/json', 'X-Dashboard-Token': jobs.token}
                conn.request(method, path, json.dumps(body) if body is not None else None, headers)
                response = conn.getresponse()
                result = response.status, json.loads(response.read())
                conn.close()
                return result
            try:
                code, data = request('GET', '/api/model/results?dataset_id=' + self.dataset_id)
                self.assertEqual(code, 200)
                self.assertEqual(data['mileage_median_model']['run_id'], self.run_id)
                payload = {'dataset_id': self.dataset_id, 'model_kind': 'mileage_median',
                           'model_version': self.run_id, 'mileage_for_analysis': ''}
                with patch('car_data.modeling.predict_vehicle', return_value={'price_vnd': 1}) as predict:
                    self.assertEqual(request('POST', '/api/model/predict', payload)[0], 200)
                    self.assertEqual(predict.call_args.args[0], self.run / 'model.joblib')
                    self.assertEqual(predict.call_args.args[1]['mileage_for_analysis'], '')
                    payload['model_version'] = '../bad'
                    self.assertEqual(request('POST', '/api/model/predict', payload)[0], 400)
                    self.assertEqual(predict.call_count, 1)
            finally:
                server.shutdown()
                worker.join(3)

    def test_filtered_report_requires_matching_inputs_and_predictions(self):
        report_root = Path(self.tmp.name) / 'reports'
        run = report_root / '20261221T144206_599471Z'
        run.mkdir(parents=True)
        (run / 'paired_test_predictions.csv').write_text('prediction', encoding='utf8')
        view = self.analysis / 'price_policy_versions' / 'policy' / 'observations.csv'
        view.write_text('reviewed view', encoding='utf8')
        test_metrics = {'mae_million_vnd': 11., 'mape_pct': 12.}
        result = {'dataset_id': self.dataset_id, 'dataset_sha256': self.info['dataset_sha256'],
                  'split_sha256': self.info['split_sha256'], 'membership_sha256': self.info['membership_sha256'],
                  'exclusions_sha256': self.info['price_exclusions_sha256'], 'derived_view_sha256': sha256_file(view),
                  'predictions_sha256': sha256_file(run / 'paired_test_predictions.csv'),
                  'train_rows': 100, 'test_rows': 20, 'eda': {'rows': 120, 'mileage_observed': 100},
                  'rq1': {'n': 90, 'age': {'association_pct_per_year': -7.}, 'log_mileage': {'beta': -.02}},
                  'rq2': {'cv_mean_mae_million_vnd': {'median_mileage': 10., 'no_mileage': 11.},
                          'exploratory_test': {'median_mileage': {'all': test_metrics}, 'no_mileage': {'all': test_metrics}}}}
        (run / 'results.json').write_text(json.dumps(result), encoding='utf8')
        report = _filtered_research_report(self.data, self.dataset_id, report_root)
        self.assertEqual(report['rows'], 120)
        self.assertEqual(report['cv']['median_mileage'], 10.)
        (run / 'paired_test_predictions.csv').write_text('changed', encoding='utf8')
        self.assertIsNone(_filtered_research_report(self.data, self.dataset_id, report_root))

    def test_reviewed_prediction_selects_pinned_verified_model(self):
        jobs = SimpleNamespace(data_dir=self.data, token='fixture-token',
                               start=lambda _: None, stop=lambda _: None, prepare=lambda _: None)
        handler = partial(DashboardHandler, directory=str(self.site), jobs=jobs)
        comparison = {'run_id':'20261222T150612_293292Z'}
        native = {'run_id':'20261223T042812_051826Z'}
        with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            def request(payload):
                conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                conn.request('POST', '/api/model/predict', json.dumps(payload),
                             {'Content-Type':'application/json', 'X-Dashboard-Token':jobs.token})
                response = conn.getresponse()
                status = response.status
                response.read()
                conn.close()
                return status
            try:
                with patch('car_data.dashboard._filtered_research_report', return_value={'rows':120}), \
                     patch('car_data.dashboard._filtered_model_comparison_report', return_value=comparison), \
                     patch('car_data.dashboard._filtered_hgb_nan_report', return_value=native), \
                     patch('car_data.dashboard._predict_group_baseline', return_value={'price_vnd':1}) as baseline, \
                     patch('car_data.modeling.predict_vehicle', return_value={'price_vnd':1}) as predict:
                    for kind, name in [('reviewed_ridge','ridge.joblib'), ('reviewed_xgboost','xgboost.joblib'),
                                       ('reviewed_hgb_median','hist_gradient_boosting.joblib'), ('reviewed_hgb_nan','model.joblib')]:
                        version = native['run_id'] if kind == 'reviewed_hgb_nan' else comparison['run_id']
                        payload = {'dataset_id':self.dataset_id, 'model_kind':kind, 'model_version':version}
                        self.assertEqual(request(payload), 200)
                        self.assertEqual(predict.call_args.args[0].name, name)
                        payload['model_version'] = '../bad'
                        self.assertEqual(request(payload), 400)
                    self.assertEqual(predict.call_count, 4)
                    payload = {'dataset_id':self.dataset_id, 'model_kind':'reviewed_baseline', 'model_version':comparison['run_id']}
                    self.assertEqual(request(payload), 200)
                    self.assertEqual(baseline.call_args.args[0].name, 'baseline.joblib')
                    payload['model_version'] = '../bad'
                    self.assertEqual(request(payload), 400)
                    self.assertEqual(baseline.call_count, 1)
            finally:
                server.shutdown()
                worker.join(3)

    def test_comparison_requires_same_cohort_split_predictions_and_all_models(self):
        report_root = Path(self.tmp.name) / 'comparison'
        run = report_root / '20261222T150612_293292Z'
        run.mkdir(parents=True)
        (run / 'test_predictions.csv').write_text('prediction', encoding='utf8')
        view = self.analysis / 'price_policy_versions' / 'policy' / 'observations.csv'
        view.write_text('reviewed view', encoding='utf8')
        names = ('baseline', 'ridge', 'hist_gradient_boosting', 'xgboost')
        for name in names:
            (run / (name + '.joblib')).write_text(name, encoding='utf8')
        metric = {'mae_million_vnd': 10., 'rmse_million_vnd': 20., 'mape_pct': 30., 'mdape_pct': 15.}
        reference = {'dataset_sha256': self.info['dataset_sha256'],
                     'split_sha256': self.info['split_sha256'], 'membership_sha256': self.info['membership_sha256'],
                     'exclusions_sha256': self.info['price_exclusions_sha256'], 'derived_view_sha256': sha256_file(view),
                     'rows': 120, 'train_rows': 100, 'test_rows': 20}
        result = {**{k: reference[k] for k in ('dataset_sha256', 'split_sha256', 'membership_sha256', 'exclusions_sha256', 'derived_view_sha256')},
                  'dataset_id': self.dataset_id, 'scope_rows': 120, 'train_rows': 100, 'test_rows': 20,
                  'test_predictions_sha256': sha256_file(run / 'test_predictions.csv'),
                  'model_sha256': {name: sha256_file(run / (name + '.joblib')) for name in names},
                  'cv_summary': {name: {'all': {**metric, 'total_n': 100}} for name in names},
                  'exploratory_test': {name: {'subgroups': {'all': {**metric, 'n': 20}}} for name in names},
                  'cv_folds': [{'fold': i, 'model': name, 'fit_ids_sha256': str(i),
                                'validation_ids_sha256': str(i)} for i in range(1, 6) for name in names],
                  'lowest_cv_mae': 'baseline'}
        path = run / 'results.json'
        path.write_text(json.dumps(result), encoding='utf8')
        loaded = _filtered_model_comparison_report(self.data, self.dataset_id, reference, report_root)
        self.assertEqual((loaded['rows'], loaded['winner'], loaded['h2_difference_pp']), (120, 'baseline', 0))
        self.assertIsNone(_filtered_model_comparison_report(self.data, self.dataset_id, {**reference, 'split_sha256': 'wrong'}, report_root))
        result['cv_folds'][0]['fit_ids_sha256'] = 'wrong'
        path.write_text(json.dumps(result), encoding='utf8')
        self.assertIsNone(_filtered_model_comparison_report(self.data, self.dataset_id, reference, report_root))
        result['cv_folds'][0]['fit_ids_sha256'] = '1'
        path.write_text(json.dumps(result), encoding='utf8')
        (run / 'ridge.joblib').write_text('changed', encoding='utf8')
        self.assertIsNone(_filtered_model_comparison_report(self.data, self.dataset_id, reference, report_root))


if __name__ == '__main__':
    unittest.main()
