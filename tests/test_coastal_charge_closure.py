import hashlib
import io
import math
import unittest
import zipfile
from research.coastal_thermal.charge_closure import agcl_offset_v, faradaic_inventory, capacitor_bound
from research.coastal_thermal.inspect_hydrovoltaic_archive import inspect


def zipped(entries):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        for name, data in entries:
            z.writestr(name, data)
    return b.getvalue()


class ChargeTests(unittest.TestCase):
    def test_activity_and_sign(self):
        self.assertEqual(agcl_offset_v(10, .5, .5), 0)
        v = agcl_offset_v(10, .1, 1)
        self.assertAlmostEqual(v, -.05618302821905766)
        self.assertAlmostEqual(v, -agcl_offset_v(10, 1, .1))

    def test_inventory(self):
        v = faradaic_inventory(.26, 160, 107.8682)
        self.assertEqual(v['charge_c_m2'], 149760)
        self.assertAlmostEqual(v['equivalent_g_m2'], 167.42795279917414)
        self.assertEqual(faradaic_inventory(0, 2, 107)['equivalent_g_m2'], 0)

    def test_capacitor(self):
        self.assertEqual(capacitor_bound(.01, .3), {'charge_c': .003, 'energy_j': .00045})
        self.assertEqual(capacitor_bound(.01, -.3), capacitor_bound(.01, .3))

    def test_invalid(self):
        for args in [(10, 0, .1), (-274, .1, .1), (math.nan, 1, 1)]:
            with self.assertRaises(ValueError):
                agcl_offset_v(*args)
        with self.assertRaises(ValueError):
            faradaic_inventory(.26, -1, 107)
        with self.assertRaises(ValueError):
            capacitor_bound(-1, 1)

    def test_archive_inventory(self):
        xlsx = zipped([('xl/workbook.xml', '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheets><sheet name="Test"/></sheets></workbook>')])
        raw = zipped([('Data/Raw Data/I-V and Power/IV_S1.xlsx', xlsx), ('Data/Readme.txt', 'synthetic')])
        v = inspect(raw, expected_md5=hashlib.md5(raw).hexdigest())
        self.assertEqual(v['file_count'], 2)
        self.assertEqual(v['workbooks']['Data/Raw Data/I-V and Power/IV_S1.xlsx'], ['Test'])
        self.assertEqual(len(v['iv_workbook_paths']), 1)
        with self.assertRaises(ValueError):
            inspect(raw)

    def test_archive_unsafe_path(self):
        raw = zipped([('../escape.txt', 'synthetic')])
        with self.assertRaises(ValueError):
            inspect(raw, expected_md5=hashlib.md5(raw).hexdigest())
