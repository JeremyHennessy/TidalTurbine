import math
import random
import unittest
from research.coastal_thermal.capillary_engine import state, sweep, salt_pe, R_V


class CapillaryTests(unittest.TestCase):
    def test_equilibrium(self):
        for separated in (False,True):
            self.assertEqual(sweep(5e6,rh=.98,separated=separated)['delivered_w_m2'],0.)
        self.assertEqual(sweep(5e6,heat_cap_w_m2=0)['delivered_w_m2'],0.)

    def test_osmotic_equivalence(self):
        pi=-1000*R_V*283.15*math.log(.98)
        a=state(1e6)
        b=state(1e6+pi,separated=True)
        for key in ('candidate_flux_kg_m2_h','converter_head_pa','delivered_w_m2'):
            self.assertAlmostEqual(a[key],b[key])
        self.assertEqual(sweep(1e6,separated=True)['delivered_w_m2'],0.)

    def test_caps_and_passivity(self):
        rng=random.Random(1101)
        for _ in range(1000):
            t=rng.uniform(0,30e6); rh=rng.uniform(.4,1); heat=rng.uniform(0,100)
            s=state(t,rh=rh,heat_cap_w_m2=heat,separated=bool(rng.randrange(2)))
            self.assertLessEqual(s['candidate_flux_kg_m2_h']*2.48e6/3600,heat+1e-10)
            self.assertLessEqual(s['delivered_w_m2'],s['hydraulic_w_m2']+1e-12)
            self.assertLessEqual(s['hydraulic_w_m2'],s['candidate_flux_kg_m2_h']*t/3.6e6+1e-12)
            self.assertGreaterEqual(s['delivered_w_m2'],0.)

    def test_tradeoff_and_salt(self):
        self.assertGreater(state(0)['candidate_flux_kg_m2_h'],state(10e6)['candidate_flux_kg_m2_h'])
        self.assertGreater(sweep(5e6)['delivered_w_m2'],sweep(.1e6)['delivered_w_m2'])
        self.assertAlmostEqual(salt_pe(.1,.01,1.,5e-10),5/9)
        self.assertAlmostEqual(salt_pe(.1,.01,.1,5e-10),50/9)

    def test_invalid(self):
        with self.assertRaises(ValueError): state(-1)
        with self.assertRaises(ValueError): state(1,rh=0)
        with self.assertRaises(ValueError): sweep(1,steps=0)
        with self.assertRaises(ValueError): salt_pe(.1,.01,0,1e-9)
