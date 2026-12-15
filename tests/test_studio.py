import json
import shutil
import tempfile
import unittest
from pathlib import Path
import film
import studio

class StudioTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/"project"
        studio.init(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def fill_design(self):
        d=studio.read(self.root/"design.json")
        c=d["concept"]
        c.update(question="Test question",selected="A",originality_evidence="Test fixture only")
        c["dimensions"]={k:"Fixture: "+k for k in studio.DIMENSIONS}
        for i,x in enumerate(c["alternatives"]):
            x.update(mechanism=f"Fixture mechanism {i}",necessity_test="test",counterfactual="test",
                     decision="selected" if i==0 else "rejected",reason="fixture")
        d["visual"]={k:"Fixture "+k for k in studio.VISUAL}
        d["facts_and_rights"]="Synthetic fixtures only"
        d["finish_design"]={k:"Fixture "+k for k in studio.finish.FINISH_DESIGN}
        d["human_direction"]={"approved":True,"by":"TEST FIXTURE","evidence":"Synthetic only"}
        d["shots"]=[dict(id=s["id"],**{k:"Fixture "+k for k in studio.SHOT_FIELDS})
                    for s in film.load(self.root)["shots"]]
        film.save(d,self.root/"design.json")

    def test_empty_design_rejected(self):
        with self.assertRaises(ValueError):
            studio.design(self.root)

    def test_complete_design(self):
        self.fill_design()
        self.assertEqual(studio.design(self.root)["status"],"complete")

    def test_shot_mismatch(self):
        self.fill_design()
        d=studio.read(self.root/"design.json")
        d["shots"].reverse()
        film.save(d,self.root/"design.json")
        with self.assertRaises(ValueError):
            studio.design(self.root)

    def test_feedback_and_duplicate(self):
        data={"approved":True,"reviewer":"TEST FIXTURE","case_id":"test",
              "decision":"reject","reason":"fixture","evidence":"fixture","scope":"fixture",
              "candidate_rule":"fixture","counterexample":"fixture"}
        film.save(data,self.root/"feedback.json")
        store=Path(self.temp.name)/"preferences.jsonl"
        studio.feedback(self.root,store)
        with self.assertRaises(ValueError):
            studio.feedback(self.root,store)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg missing")
    def test_render_qa_review_release(self):
        # Synthetic test only, not an artistic or human approval.
        root=self.root
        spec={"schema_version":1,"title":"Fixture","width":160,"height":240,"fps":24,
              "target_duration":2,"shots":[{"id":"T1","kind":"video",
              "source":"assets/clip.mp4","duration":2}],"audio":None}
        film.save(spec,root/"timeline.json")
        film.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=160x240:r=24:d=2",
                  "-c:v","libx264","-pix_fmt","yuv420p",root/"assets"/"clip.mp4"])
        self.fill_design()
        studio.render(root)
        q=studio.qa(root)
        self.assertEqual(q["status"],"pass")
        ref=studio.reference(root/"output"/"preview.mp4",root/"reference")
        self.assertTrue(ref["representative_frames"])
        r=studio.read(root/"review.json")
        r.update(bindings=q["bindings"],qa_sha256=q["qa_sha256"],reviewer="TEST FIXTURE",approved=True,
                 viewed_full=True,sound_reviewed=True,rights_and_facts_evidence="synthetic",
                 risk_disposition="synthetic fixture")
        for x in r["scores"].values():
            x.update(score=9,evidence="synthetic fixture")
        for x in r["vetoes"].values():
            x.update(status="pass",evidence="synthetic fixture")
        r["vetoes"]["physics"]["status"]="fail"
        film.save(r,root/"review.json")
        with self.assertRaises(ValueError):
            studio.review(root)
        r["vetoes"]["physics"]["status"]="pass"
        film.save(r,root/"review.json")
        self.assertEqual(studio.review(root)["score"],90)
        timeline=root/"timeline.json"
        old=timeline.read_bytes()
        timeline.write_bytes(old+b"\n")
        with self.assertRaises(ValueError):
            studio.review(root)
        timeline.write_bytes(old)
        studio.release(root)
        self.assertEqual(studio.digest(root/"output"/"final.mp4"),q["bindings"]["preview"])
        with self.assertRaises(ValueError):
            studio.release(root)

if __name__=="__main__":
    unittest.main()
