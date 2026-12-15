import tempfile
import unittest
from pathlib import Path
import film
import promo

class PromoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        film.init(self.root)
        promo.init(self.root)
        cats=["nature","heritage","food","living_culture"]*2
        self.spec={"target_duration":60,"narration_mode":"none","caption_mode":"subtitles","shots":[]}
        p={"schema_version":1,"scope":"full_destination","destination":"Fixture","audience_promise":"test",
           "visual_mechanism":"test","reference_breakdown":"test","visual_bible_evidence":"test",
           "proof":{"file":"assets/proof.mp4","duration":10,"approved":True,"by":"FIXTURE","evidence":"test"},
           "selection":{"approved":True,"by":"FIXTURE","evidence":"test"},"shots":[],"cuts":[]}
        for i,cat in enumerate(cats):
            sid=f"S{i}"
            src=f"assets/{sid}.png"
            self.spec["shots"].append({"id":sid,"source":src,"duration":7.5,"enhancement":{"method":"ai_retouch"}})
            c=[{"file":src,"treatment":"test","reason":"test","decision":"selected"},
               {"file":f"assets/{sid}b.png","treatment":"test","reason":"test","decision":"rejected"}]
            if i<3:
                c.append({"file":f"assets/{sid}c.png","treatment":"test","reason":"test","decision":"rejected"})
            p["shots"].append({"id":sid,"category":cat,"subject":f"{cat}{i}","local_evidence":"test",
                "visual_design":"test","narrative_function":"test","motion_reason":"test","source_rights":"test",
                "method":"ai_retouch" if i<2 else "photography","shot_size":["macro","medium","wide"][i%3],
                "hero":i<3,"production_task":"test","protected_features":"test","candidates":c})
            if i:
                p["cuts"].append({"from":f"S{i-1}","to":sid,"type":"match" if i<3 else "contrast","reason":"test",
                    "feature":"test","out_frame":"assets/out.png","in_frame":"assets/in.png",
                    "out_anchor":[.5,.5],"in_anchor":[.51,.5]})
        self.p=p
        self.save()

    def tearDown(self):
        self.tmp.cleanup()

    def save(self):
        film.save(self.p,self.root/"promo.json")

    def test_valid(self):
        self.assertEqual(promo.validate(self.root,self.spec)["hero_shots"],3)

    def test_no_food_rejected(self):
        for s in self.p["shots"]:
            if s["category"]=="food":
                s["category"]="other"
        self.save()
        with self.assertRaisesRegex(ValueError,"Insufficient food"):
            promo.validate(self.root,self.spec)

    def test_no_raw_only(self):
        for s in self.p["shots"]:
            s["method"]="photography"
        self.save()
        with self.assertRaisesRegex(ValueError,"hero shots"):
            promo.validate(self.root,self.spec)

    def test_mismatch_anchor(self):
        self.p["cuts"][0]["in_anchor"]=[.8,.8]
        self.save()
        with self.assertRaisesRegex(ValueError,"anchor jump"):
            promo.validate(self.root,self.spec)

    def test_no_approval_or_missing_assets(self):
        self.p["proof"]["approved"]=False
        self.save()
        with self.assertRaises(ValueError):
            promo.validate(self.root,self.spec)
        self.p["proof"]["approved"]=True
        self.save()
        with self.assertRaises(ValueError):
            promo.validate(self.root,self.spec,True)

if __name__=="__main__":
    unittest.main()
