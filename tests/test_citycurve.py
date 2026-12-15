import tempfile
import unittest
from pathlib import Path
import film
import citycurve
import rights
import finish

ARC=[[.1,.65],[.3,.3],[.5,.2],[.7,.3],[.9,.65]]
S=[[.1,.7],[.25,.2],[.5,.5],[.75,.8],[.9,.3]]
FLAT=[[.1,.5],[.5,.5],[.9,.5]]

class CurveTests(unittest.TestCase):
    def test_identical(self):
        m=citycurve.compare(ARC,ARC,1920,1080)
        self.assertTrue(m["passed"])
        self.assertAlmostEqual(m["rmse"],0)

    def test_wrong_shape(self):
        self.assertFalse(citycurve.compare(ARC,S,1920,1080)["passed"])
        self.assertFalse(citycurve.compare(ARC,FLAT,1920,1080)["passed"])

    def test_fit_translation_scale(self):
        # Known legal crop, 1.25 uniform scale and 10% horizontal offset.
        src=[[.2,.6],[.35,.35],[.5,.3],[.65,.35],[.8,.6]]
        tgt=[[1.25*x-.1,1.25*y-.125] for x,y in src]
        m=citycurve.fit(src,tgt,1920,1080,1920,1080)
        self.assertTrue(m["passed"])
        self.assertLess(m["rmse"],.003)
        self.assertAlmostEqual(m["scale_width"]/m["scale_height"],1920/1080,delta=.005)

    def test_invalid_points(self):
        for points in ([[0,0],[0,0],[1,1]],[[0,0],[.5,.5],[2,1]]):
            with self.assertRaises(ValueError):
                citycurve.compare(points,ARC,1920,1080)

    def test_render_filter(self):
        shot={"kind":"still","fit":"cover","curve_frame":{"source":ARC,"target":ARC}}
        vf=finish.video_filter(shot,320,240,24,(320,240))
        self.assertIn("crop=320:240:",vf)

class RightsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        film.init(self.root)
        self.spec={"shots":[{"id":"A","source":"assets/a.png","duration":10,"reality_mode":"artistic_reconstruction","artistic_changes":"light","local_invariants":"shape"}]}
        self.r={"schema_version":1,"intended_use":"commercial test","disclosure":"AI reconstruction","font_rights":"fixture","assets":[{"file":"assets/a.png","kind":"independent_ai","source":"own generation","permission":"fixture","evidence":"fixture","attribution":"fixture","cleared":True,"tool":"fixture","prompt":"fixture","inputs_and_terms":"fixture","uses_reference_pixels":False}]}

    def tearDown(self):
        self.tmp.cleanup()

    def save(self):
        film.save(self.r,self.root/"rights.json")

    def test_own_generation(self):
        self.save()
        self.assertEqual(rights.validate(self.root,self.spec)["original_runtime_share"],1)

    def test_unlicensed(self):
        self.r["assets"][0]["cleared"]=False
        self.save()
        with self.assertRaises(ValueError):
            rights.validate(self.root,self.spec)

    def test_no_original_share(self):
        self.r["assets"][0]["kind"]="licensed_stock"
        self.save()
        with self.assertRaisesRegex(ValueError,"70%"):
            rights.validate(self.root,self.spec)

    def test_reference_repaint(self):
        self.r["assets"][0]["uses_reference_pixels"]=True
        self.save()
        with self.assertRaises(ValueError):
            rights.validate(self.root,self.spec)

    def test_generated_not_documentary(self):
        self.spec["shots"][0]["reality_mode"]="documentary"
        self.save()
        with self.assertRaises(ValueError):
            rights.validate(self.root,self.spec)

if __name__=="__main__":
    unittest.main()
