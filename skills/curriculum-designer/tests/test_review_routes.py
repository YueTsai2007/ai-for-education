import copy, importlib.util, json, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'examples/review-routes'
def loader():
    spec=importlib.util.spec_from_file_location('route_artifact',BASE/'build.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
class ReviewRoutes(unittest.TestCase):
    def setUp(self):self.d=json.loads((BASE/'routes.json').read_text());self.builder=loader()
    def test_export(self):self.assertEqual(self.builder.build(self.d),(HERE.parents[2]/'examples/linalg-review-routes.html').read_text())
    def test_budgets(self):
        m={x['id']:x for x in self.d['modules']};a,b=self.d['routes']
        self.assertEqual([sum(m[i]['minutes'] for i in r['nodes']) for r in [a,b]],[30,60])
        self.assertEqual(set(b['nodes'])-set(a['nodes']),{'sa','sb','sc','sd'})
    def test_objective_key(self):
        a,b,c,d=[q['answer'] for q in self.d['questions']]
        self.assertEqual(2*a+3,7);self.assertEqual(b,-2*(-2)**4);self.assertEqual(c,-2*4)
        self.assertEqual((2*1-2)**2+(d-3)*4,0)
    def test_faults(self):
        for fault in ('missing','exit','support','repeat','pre','budget'):
            with self.subTest(fault=fault):
                d=copy.deepcopy(self.d);r=d['routes'][0];nodes=r['nodes']
                if fault=='missing':nodes.remove('c')
                if fault=='exit':nodes.remove('exit')
                if fault=='support':nodes.insert(2,'sa');r['budget']+=8  # still not a fast route
                if fault=='repeat':nodes.insert(2,'a')
                if fault=='pre':next(m for m in d['modules'] if m['id']=='b')['prerequisites']=['sa']
                if fault=='budget':r['budget']=29
                with self.assertRaises(ValueError):self.builder.validate(d)
if __name__=='__main__':unittest.main()
