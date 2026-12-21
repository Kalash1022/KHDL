"""Check the functional-form diagnostic and uncertainty calculations."""
import unittest
import numpy as np
import pandas as pd
import statsmodels.api as sm

from car_data.rq1_extended import add_age_hinges, grouped_cv, percent_from_slope, slope_result


class Rq1ExtendedTests(unittest.TestCase):
    def test_piecewise_group_cv_detects_known_slope_changes(self):
        rng=np.random.default_rng(42)
        ages=np.tile(np.arange(26,dtype=float),8)
        frame=add_age_hinges(pd.DataFrame({'car_age':ages}))
        piece=np.column_stack([np.ones(len(ages)),frame.car_age,frame.age_after_5,frame.age_after_15])
        linear=piece[:,:2]
        y=20-.01*ages-.12*frame.age_after_5+.08*frame.age_after_15+rng.normal(0,.01,len(ages))
        groups=np.arange(len(ages))//2
        cv=grouped_cv(linear,piece,y,groups)
        self.assertEqual(len(cv['folds']),5)
        self.assertLess(cv['mean_piecewise_mae_log'],cv['mean_linear_mae_log']/5)

    def test_combined_slope_confidence_interval_uses_covariance(self):
        rng=np.random.default_rng(9)
        frame=add_age_hinges(pd.DataFrame({'car_age':np.tile(np.arange(26,dtype=float),10)}))
        x=sm.add_constant(frame[['car_age','age_after_5','age_after_15']])
        y=20-.02*x.car_age-.08*x.age_after_5+.03*x.age_after_15+rng.normal(0,.03,len(x))
        fit=sm.OLS(y,x).fit(cov_type='HC3')
        result=slope_result(fit,['car_age','age_after_5'])
        expected=percent_from_slope(-.10)
        self.assertLess(result['confidence_interval_pct'][0],expected)
        self.assertGreater(result['confidence_interval_pct'][1],expected)


if __name__=='__main__':
    unittest.main()
