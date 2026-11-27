import unittest
from research.coastal_thermal.pore_screen import screen


class PoreScreenTests(unittest.TestCase):
    def test_equilibrium_and_zero_flux(self):
        for kw in ({'rh': .98}, {'flux_kg_m2_h': 0}, {'zeta_v': 0}):
            self.assertEqual(screen(100, 4, .6, **kw)['ionic_load_w_m2'], 0)

    def test_passive_energy_ledger(self):
        for radius in (20, 50, 100, 200, 500):
            for f in (1, .001, .00001, .0000001):
                x = screen(radius, 4, .6, area_fraction=f)
                self.assertEqual(x['status'], 'conditional_screen')
                self.assertLessEqual(x['ionic_load_w_m2'], x['hydraulic_w_m2'])
                self.assertLessEqual(x['hydraulic_w_m2'], x['vapour_work_w_m2'])
                self.assertLessEqual(x['actual_flux_kg_m2_h'], .1 + 1e-12)

    def test_geometry_tradeoff(self):
        x = screen(100, .01, .001)
        self.assertEqual(x['status'], 'conditional_screen')
        f = x['ideal_area_fraction']
        best = screen(100, .01, .001, area_fraction=f)
        self.assertAlmostEqual(best['pressure_pa'], best['pressure_cap_pa'])
        self.assertAlmostEqual(best['ionic_load_w_m2'], .00021876962439501793)
        self.assertGreater(best['ionic_load_w_m2'], x['ionic_load_w_m2'])
        for factor in (.5, 2):
            self.assertLess(screen(100, .01, .001, area_fraction=f*factor)['ionic_load_w_m2'], best['ionic_load_w_m2'])

    def test_surface_conductance_at_same_head(self):
        # At head-limited operating point, increasing conductance lowers power.
        a = screen(100, .01, .001, area_fraction=1e-7)
        b = screen(100, .01, .001, area_fraction=1e-7, surface_s=1e-9)
        self.assertAlmostEqual(a['pressure_pa'], b['pressure_pa'])
        self.assertLess(b['ionic_load_w_m2'], a['ionic_load_w_m2'])

    def test_domain_and_validation(self):
        self.assertEqual(screen(20, .01, .001)['status'], 'outside_thin_edl_screen')
        self.assertEqual(screen(100, .01, .001, zeta_v=1)['status'], 'nonpassive_approximation')
        with self.assertRaises(ValueError):
            screen(100, 4, .6, area_fraction=0)
        with self.assertRaises(ValueError):
            screen(100, 4, .6, rh=0)
