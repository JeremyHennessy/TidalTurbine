import math
import unittest
from research.coastal_thermal.vapour_budget import vapour_work, gross_screen


class VapourBudgetTests(unittest.TestCase):
    def test_equilibrium(self):
        self.assertEqual(vapour_work(10, .98), 0)
        self.assertEqual(vapour_work(10, 1), 0)
        self.assertEqual(vapour_work(10, 1, 1), 0)

    def test_scenario_and_units(self):
        self.assertAlmostEqual(vapour_work(10, .8), 26520.346666475735)
        self.assertAlmostEqual(gross_screen(10, .8, .1), .07366762962909927)
        self.assertEqual(gross_screen(10, .8, 0), 0)
        self.assertEqual(gross_screen(10, .8, .1, 0), 0)

    def test_humidity_and_activity(self):
        self.assertGreater(vapour_work(10, .5), vapour_work(10, .8))
        self.assertGreater(vapour_work(10, .8, 1), vapour_work(10, .8, .98))

    def test_invalid(self):
        for t, r, a in [(10,0,.98),(10,1.1,.98),(10,.8,0),(-274,.8,.98),(math.nan,.8,.98)]:
            with self.assertRaises(ValueError):
                vapour_work(t,r,a)
        for f, eta in [(-1,.1),(.1,1.01),(.1,math.inf)]:
            with self.assertRaises(ValueError):
                gross_screen(10,.8,f,eta)
