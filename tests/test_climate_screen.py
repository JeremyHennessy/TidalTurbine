import unittest
from research.coastal_thermal.climate_screen import power,screen,land,marine,saturation_pa,summarize

HEADER='Climate ID,Station Name,Date/Time (LST),Temp (°C),Rel Hum (%),Wind Spd (km/h),Temp Flag,Rel Hum Flag,Wind Spd Flag\n'
class ClimateTests(unittest.TestCase):
    def test_equilibrium(self):
        self.assertEqual(power(10,1,3,1e6)[0],0)
        self.assertEqual(power(0,.5,3,1e6)[0],0)
        self.assertEqual(power(10,.5,3,0)[0],0)
    def test_coupled(self):
        self.assertGreater(screen(10,.5,3,1e6)[0],screen(10,.95,3,1e6)[0])
        self.assertGreater(screen(10,.8,3,1e6,sea=15,water_h=10)[0],screen(10,.8,3,1e6)[0])
        self.assertAlmostEqual(saturation_pa(0),610.8)
    def test_land_identity_flags_duplicates(self):
        raw=(HEADER+'8205092,SHEARWATER RCS,2025-01-01 00:00,10,80,36,,,\n8205092,SHEARWATER RCS,2025-01-01 01:00,10,80,36,E,,\n8205092,SHEARWATER RCS,2025-01-01 02:00,10,80,36,,,\n8205092,SHEARWATER RCS,2025-01-01 02:00,10,80,36,,,\n').encode()
        rows,bad,n=land(raw,1)
        self.assertEqual(len(rows),1); self.assertEqual(next(iter(rows)).hour,4)
        self.assertEqual(next(iter(rows.values())),(10,.8,10))
        self.assertEqual(bad,{'flagged':1,'duplicate_rows':1})
        self.assertEqual(summarize(rows)['hours'],1)
        with self.assertRaises(ValueError):land(raw.replace(b'8205092',b'0000000'),1)
    def test_marine_units_and_position(self):
        raw=b'time,air_temp_avg,surface_temp_avg,wind_spd_avg,precise_lat,precise_lon\nUTC,degree_C,degree_C,m s-1,degrees_north,degrees_east\n2025-01-01T04:05:00Z,5,8,2,44.5559,-63.54446\n2025-01-01T04:35:00Z,7,10,4,44.5559,-63.54446\n2025-01-01T05:00:00Z,7,10,4,45,-63.54446\n'
        rows,bad=marine(raw);self.assertEqual(list(rows.values()),[(6,9,3)]);self.assertEqual(bad,{'position':1})
        with self.assertRaises(ValueError):marine(raw.replace(b'degree_C',b'F'))

    def test_missing_quality_flag_is_not_blank(self):
        raw=(HEADER+'8205092,SHEARWATER RCS,2025-01-01 00:00,10,80,36,,\n').encode()
        rows,bad,n=land(raw,1)
        self.assertEqual(rows,{})
        self.assertEqual(bad,{'malformed_or_short_row':1})
