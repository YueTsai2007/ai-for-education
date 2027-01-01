import importlib.util, math, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;SRC=HERE.parent/'examples/quadratic-frame'
def model(angle):
    t=math.radians(angle);x,y=2*math.cos(t),-2*math.sin(t)
    # Double-angle scalar identities, independently of the JS basis-vector implementation.
    a,b,d=2+math.sin(2*t),math.cos(2*t),2-math.sin(2*t)
    return x,y,a,b,d
class QuadraticFrame(unittest.TestCase):
    def test_export(self):
        spec=importlib.util.spec_from_file_location('frame_artifact',SRC/'build.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertEqual(m.build(),(HERE.parents[2]/'examples/quadratic-frame-essay.html').read_text())
    def test_two_bad_pairings(self):
        x,y,a,b,d=model(45)
        self.assertAlmostEqual(a*2**2,12);self.assertAlmostEqual(2*x*x+2*x*y+2*y*y,4)
        self.assertAlmostEqual(a,3);self.assertAlmostEqual(b,0);self.assertAlmostEqual(d,1)
    def test_sweep(self):
        for half in range(-90,181):
            t=half/2;x,y,a,b,d=model(t);c=math.cos(math.radians(t));s=math.sin(math.radians(t))
            self.assertAlmostEqual(a*x*x+2*b*x*y+d*y*y,8)
            self.assertAlmostEqual(c*x-s*y,2);self.assertAlmostEqual(s*x+c*y,0)
    def test_new_witness(self):
        t=-math.pi/4;x,y=math.sin(t),math.cos(t);self.assertAlmostEqual(x*x+3*y*y,2)
if __name__=='__main__':unittest.main()
