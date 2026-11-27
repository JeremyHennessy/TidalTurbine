from datetime import datetime, timezone
import unittest
from research.coastal_thermal.ndbc_archive import analyze, summarize, transition_screen
from decimal import Decimal

HEADER = '#YY MM DD hh mm WDIR WSPD GST WVHT DPD APD MWD PRES ATMP WTMP DEWP VIS PTDY TIDE\n#yr mo dy hr mn degT m/s m/s m sec sec degT hPa degC degC degC nmi hPa ft\n'


def row(hour, air, sea, dew='MM'):
    return f'2014 03 04 {hour:02d} 00 270 8 10 1.6 7 MM MM 1028.9 {air} {sea} {dew} MM MM MM\n'


class ArchiveTests(unittest.TestCase):
    def test_pin_and_units(self):
        with self.assertRaises(ValueError):
            analyze(HEADER.encode())
        with self.assertRaises(ValueError):
            analyze(HEADER.replace('degC','degF').encode(),require_pin=False)

    def test_coverage_and_reversal(self):
        start=datetime(2014,3,4,tzinfo=timezone.utc)
        end=start.replace(hour=5)
        raw=(HEADER+row(0,'-3','2')+row(1,'7','2','1')+row(2,'MM','1')+row(3,'0','50')+row(4,'1','1')).encode()
        r=analyze(raw,start=start,end=end,require_pin=False)
        self.assertEqual(r['expected_hours'],6)
        self.assertEqual(r['unrepresented_hours'],1)
        self.assertEqual(r['coverage'],.5)
        self.assertEqual(r['overall']['threshold_counts']['5'],2)
        self.assertEqual(r['overall']['equal_n'],1)
        self.assertEqual(r['counts']['paired_dewpoint_hours'],1)
        self.assertEqual(r['counts']['missing_or_invalid_pair'],1)
        self.assertEqual(r['counts']['screening_temperature_range'],1)

    def test_duplicate_fails_closed(self):
        t=datetime(2014,3,4,tzinfo=timezone.utc)
        r=analyze((HEADER+row(0,'1','2')+row(0,'1','2')).encode(),start=t,end=t,require_pin=False)
        self.assertEqual(r['overall']['n'],0)
        self.assertEqual(r['counts']['duplicate_timestamp_hours_excluded'],1)

    def test_decimal_boundary_and_equilibrium(self):
        r=summarize([(Decimal('0.1'),Decimal('5.1')),(Decimal('2'),Decimal('2'))])
        self.assertEqual(r['threshold_counts']['5'],1)
        self.assertAlmostEqual(r['scenario_mean_gross_w_m2'],25/(278.25*2))

    def test_transition_strict_margin(self):
        pairs=[(Decimal('-3'),Decimal('1')),(Decimal('3'),Decimal('1'))]
        r=transition_screen(pairs,Decimal('1'))
        self.assertEqual(r['best_hours'],1)
        self.assertIn(-1.0,r['best_transition_c'])
        self.assertNotIn(0.0,r['best_transition_c'])
        self.assertEqual(r['gadolinium_20c_hours'],0)
