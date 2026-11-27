import copy
import unittest
from research.coastal_thermal.geometry_audit import audit, GEOMETRY, SHA


def fixture():
    blocks=[]
    for s in GEOMETRY:
        for j,c in enumerate(('1uM KCl','10uM KCl','100uM KCl','1 mM KCl','10 mM KCl','100 mM KCl','1 M KCl')):
            val = -float(s*(j+1))
            blocks.append({'sample':s,'concentration':c,'runs':[{'min_vi':val,'n':21,'test_id':f'{s}/{j}/{i}'} for i in range(3)],'mean_sampled_min_vi':val,'gaps_or_partial_rows':[[1,2]] if s==7 else []})
    b=copy.deepcopy(blocks[0]); b['concentration']='DI water'; b['runs'][0]['test_id']='DI'; blocks.append(b)
    return {'schema':'CTEG-IV-007','source':{'sha256':SHA},'blocks':blocks}


class GeometryAuditTests(unittest.TestCase):
    def test_flagged_and_ratios(self):
        d=fixture(); r=audit(d)
        self.assertEqual(r['excluded_samples_sensitivity'],[7])
        self.assertEqual(len(r['within_sample_ratios']),9)
        self.assertTrue(all(x['ratio_100mM_to_1mM']==1.5 for x in r['within_sample_ratios']))
    def test_duplicate_and_missing(self):
        d=fixture(); d['blocks'][7]['runs']=copy.deepcopy(d['blocks'][0]['runs']); d['blocks'][7]['mean_sampled_min_vi']=d['blocks'][0]['mean_sampled_min_vi']
        self.assertEqual(audit(d)['excluded_samples_sensitivity'],[1,4,7])
        d['blocks'].pop()
        with self.assertRaises(ValueError): audit(d)
    def test_inconsistent_extrema(self):
        d=fixture(); d['blocks'][0]['mean_sampled_min_vi']=0
        with self.assertRaises(ValueError): audit(d)
