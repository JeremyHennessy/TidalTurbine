import math
import unittest
from research.coastal_thermal.material_gate import (
    FARADAY_C_MOL, oxidation_charge_c, equivalent_mass_g,
    constant_load_charge_c, footprint_density, area_for_load_m2,
)


class MaterialGateTests(unittest.TestCase):
    def test_faraday_charge_and_inverse(self):
        self.assertAlmostEqual(oxidation_charge_c(26.9815385, 26.9815385, 3), 3 * FARADAY_C_MOL)
        self.assertAlmostEqual(equivalent_mass_g(oxidation_charge_c(.012, 26.9815385, 3), 26.9815385, 3), .012)
        self.assertEqual(equivalent_mass_g(0, 65.38, 2), 0)

    def test_constant_load_audit(self):
        q = constant_load_charge_c(10e-6, .3, 72)
        self.assertAlmostEqual(q, 8.64)
        self.assertAlmostEqual(equivalent_mass_g(q, 26.9815385, 3), .000805374, places=8)
        self.assertAlmostEqual(constant_load_charge_c(.001, .3, 72), 864)

    def test_single_layer_sizing(self):
        density = footprint_density(.007, .5, .3, .6)
        self.assertAlmostEqual(density, .00063)
        self.assertAlmostEqual(area_for_load_m2(.001, density), 1.5873015873)
        self.assertIsNone(area_for_load_m2(.001, 0))
        self.assertEqual(footprint_density(.007, .5, 0, .6), 0)

    def test_invalid_inputs(self):
        for args in [(-1, 26.98, 3), (1, 0, 3), (1, 26.98, 0), (math.nan, 26.98, 3)]:
            with self.assertRaises(ValueError):
                oxidation_charge_c(*args)
        for factors in [(1.1, .5, .5), (.5, -.1, .5), (.5, .5, math.nan)]:
            with self.assertRaises(ValueError):
                footprint_density(.007, *factors)
        with self.assertRaises(ValueError):
            constant_load_charge_c(1e-5, 0, 72)
        with self.assertRaises(ValueError):
            area_for_load_m2(.001, -1)
