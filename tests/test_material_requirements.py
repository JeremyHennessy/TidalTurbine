import math
import random
import unittest
from research.coastal_thermal.material_requirements import coefficients, eta_max, operating_point, requirement


class RequirementTests(unittest.TestCase):
    def test_open_short_and_beta(self):
        h, m, g = 4., -2., 2.
        c = coefficients(h-m*m/g, m/g, g)
        self.assertEqual((c['h_short'], c['m'], c['z'], c['beta']), (4., -2., .5, 1.))
        self.assertAlmostEqual(c['eta_max'], (math.sqrt(2)-1)/(math.sqrt(2)+1))

    def test_endpoints_and_reversal(self):
        for x in (0, 1):
            self.assertEqual(operating_point(4, 2, 2, 1, 100, .5, x)['gross_w_m2'], 0)
        a = operating_point(4, 2, 2, 1, 100, .5, .5)
        b = operating_point(4, -2, 2, 1, 100, .5, .5)
        self.assertEqual(a['gross_w_m2'], b['gross_w_m2'])
        self.assertEqual(a['voltage_v'], -b['voltage_v'])

    def test_optimal_load_and_passivity(self):
        rng = random.Random(1020)
        for _ in range(1000):
            z = rng.uniform(0, .999)
            m = math.sqrt(z)
            x = 1/(1+math.sqrt(1-z))
            r = operating_point(1, m, 1, 2, .2, .3, x)
            self.assertAlmostEqual(r['eta'], eta_max(z))
            self.assertLessEqual(r['flux_m_s'], .2+1e-12)
            self.assertLessEqual(r['gross_w_m2'], r['hydraulic_w_m2']+1e-12)
            for other in (.1,.5,.9):
                self.assertLessEqual(operating_point(1,m,1,2,.2,.3,other)['eta'], r['eta']+1e-12)

    def test_inverse_and_caps(self):
        r = requirement(.001,.1,1e6)
        self.assertAlmostEqual(r['eta_required'], .06)
        self.assertAlmostEqual(eta_max(r['z_required']), .06)
        self.assertEqual(requirement(.001,0,1e6)['status'], 'no_resource')
        self.assertEqual(requirement(.001,.1,1e4)['status'], 'infeasible_even_ideal_passive')
        self.assertGreater(requirement(.001,.1,1e6,auxiliary_w_m2=.001)['z_required'], r['z_required'])

    def test_invalid(self):
        for args in ((0,1,1),(1,1,0),(1,math.nan,1)):
            with self.assertRaises(ValueError): coefficients(*args)
        with self.assertRaises(ValueError): operating_point(1,2,1,1,1,1,.5)
        with self.assertRaises(ValueError): requirement(.001,.1,1e6,delivery=0)
        with self.assertRaises(ValueError): eta_max(1)
