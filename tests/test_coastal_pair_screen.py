import math
import random
import unittest
from research.coastal_thermal.pair_screen import pair, optimum_series_fraction, required_voltage_multiplier


class PairScreenTests(unittest.TestCase):
    def test_identical_and_opposite(self):
        r=pair(.3,-.3,10,10)
        self.assertAlmostEqual(r['series_voltage_v'],.6)
        for k in ('series_gross_w_m2','parallel_gross_w_m2','independent_w_m2','best_single_w_m2'):
            self.assertAlmostEqual(r[k],.00225)
        raw=pair(.3,-.3,10,10,align=False)
        self.assertEqual(raw['series_gross_w_m2'],0)
        self.assertEqual(raw['parallel_gross_w_m2'],0)
        self.assertAlmostEqual(raw['parallel_circulation_a_m2'],.015)

    def test_fixed_area_bound(self):
        rng=random.Random(938)
        for _ in range(2000):
            e1,e2=(rng.uniform(-1,1) for _ in range(2))
            r1,r2=(10**rng.uniform(-2,2) for _ in range(2))
            f=rng.uniform(.001,.999)
            for align in (False,True):
                r=pair(e1,e2,r1,r2,f,align=align,leak_ratio=.5)
                for k in ('series_gross_w_m2','parallel_gross_w_m2','series_shunted_load_w_m2'):
                    self.assertLessEqual(r[k],r['independent_w_m2']+1e-12)
                self.assertLessEqual(r['independent_w_m2'],r['best_single_w_m2']+1e-12)

    def test_optimum(self):
        f=optimum_series_fraction(10,20)
        p=pair(.3,-.2,10,20,f)['series_gross_w_m2']
        self.assertAlmostEqual(p,.25/(4*(math.sqrt(10)+math.sqrt(20))**2))
        for i in range(1,100):
            self.assertLessEqual(pair(.3,-.2,10,20,i/100)['series_gross_w_m2'],p)

    def test_shunt_and_target(self):
        r=pair(.3,-.2,10,20,leak_ratio=1)
        self.assertAlmostEqual(r['series_shunted_load_w_m2'],r['series_gross_w_m2']/2)
        k=required_voltage_multiplier(r['series_gross_w_m2'],r['best_single_w_m2'],leak_ratio=1)
        self.assertAlmostEqual(pair(.3*k,-.2*k,10,20,leak_ratio=1)['series_shunted_load_w_m2'],r['best_single_w_m2'])

    def test_validation(self):
        for args in ((.3,.2,0,20,.5),(.3,.2,10,20,0),(math.nan,.2,10,20,.5)):
            with self.assertRaises(ValueError): pair(*args)
        with self.assertRaises(ValueError): pair(.3,.2,10,20,leak_ratio=0)
        with self.assertRaises(ValueError): required_voltage_multiplier(0,1)
