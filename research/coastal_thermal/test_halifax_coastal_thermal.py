import math
import unittest
from halifax_coastal_thermal import power_screen, screen, summary, source_url

HEADER = 'time,air_temp_avg,surface_temp_avg,precise_lat,precise_lon\nUTC,degree_C,degree_C,degrees_north,degrees_east\n'

class ThermalTests(unittest.TestCase):
    def test_equilibrium_and_reversal(self):
        self.assertEqual(power_screen(5, 5), 0)
        self.assertEqual(power_screen(-5, 5), power_screen(5, -5))
        self.assertAlmostEqual(power_screen(-5, 5), 100/278.15)
    def test_invalid(self):
        for a in (math.nan, math.inf, -273.15):
            with self.assertRaises(ValueError):
                power_screen(a, 5)
    def test_qc_and_coverage(self):
        raw = (HEADER + '2024-01-01T00:00:00Z,0,8,44.5559,-63.54447\n'
               '2024-01-01T00:00:00Z,0,8,44.5559,-63.54447\n'
               '2024-01-01T00:30:00Z,2,6,44.5559,-63.54447\n'
               '2024-01-01T01:00:00Z,83.6,8,44.5559,-63.54447\n'
               '2024-01-01T02:00:00Z,0,8,45,-68\n'
               '2024-01-01T03:00:00Z,0,8,44.5559,-63.54447\n'
               '2024-01-01T03:00:00Z,1,8,44.5559,-63.54447\n'
               '2024-01-01T04:00:00Z,NaN,8,44.5559,-63.54447\n').encode()
        r = screen(raw, 2024)
        self.assertEqual(r['overall']['n'], 1)
        self.assertEqual(r['overall']['mean_abs_delta_c'], 6)
        self.assertEqual(r['expected_hours'], 8784)
        self.assertEqual(r['coverage'], 1/8784)
        self.assertEqual(r['rejected'], {'screening_temperature_range':1, 'screening_position':1, 'invalid_or_missing':1, 'conflicting_timestamp_groups':1})
        self.assertEqual(r['months']['2']['expected_hours'], 696)
    def test_empty_and_schema(self):
        self.assertIsNone(summary([])['mean_abs_delta_c'])
        with self.assertRaises(ValueError):
            screen(b'time,foo\nUTC,bar\n', 2025)
        self.assertIn('2026-01-01', source_url(2025))

if __name__ == '__main__':
    unittest.main()
