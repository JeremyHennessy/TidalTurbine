import unittest
from research.coastal_thermal.iv_replay import column,colnum,curve,blocks,CONCENTRATIONS


class IVReplayTests(unittest.TestCase):
    def test_column_roundtrip(self):
        for n in range(1,100):
            self.assertEqual(colnum(column(n)),n)

    def test_signed_power(self):
        r=curve([(-.5,-.01),(.1,-.01),(.3,.01)])
        self.assertAlmostEqual(r['max_vi'],.005)
        self.assertAlmostEqual(r['min_vi'],-.001)
        self.assertEqual(r['min_vi_v'],.1)

    def test_three_runs_and_header(self):
        cells={}
        for vc,label in zip(['B','J','R','Z','AH','AP','AX'],CONCENTRATIONS):
            n=colnum(vc); cells[column(n+2)+'2']=label
            for r,v in [(3,.1),(4,.2)]:
                cells[vc+str(r)]=v
                for k in (1,2,3): cells[column(n+k)+str(r)]=-float(k)
        result=blocks(cells,1)
        self.assertEqual(len(result),7)
        self.assertAlmostEqual(result[0]['mean_sampled_min_vi'],-.4)
        self.assertEqual([r['n'] for r in result[0]['runs']],[2,2,2])
        cells['D2']='wrong'
        with self.assertRaises(ValueError): blocks(cells,1)
