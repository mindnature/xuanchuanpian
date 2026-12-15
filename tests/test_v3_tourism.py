"""Synthetic geometry integration fixture, not human aesthetic approval."""
import math
import shutil
import tempfile
import unittest
from pathlib import Path
import citycurve
import film
import promo
import studio

ARC=[[.1,.65],[.3,.3],[.5,.2],[.7,.3],[.9,.65]]

def fixture_image(path,points,seed,w=160,h=96):
    # Known visible polygonal contour, different background/foreground treatments.
    pts=[(x*(w-1),y*(h-1)) for x,y in points]
    data=bytearray()
    for y in range(h):
        for x in range(w):
            height=None
            for (ax,ay),(bx,by) in zip(pts,pts[1:]):
                if ax<=x<=bx:
                    height=ay+(by-ay)*(x-ax)/(bx-ax)
                    break
            if height is not None and abs(y-height)<1.5:
                color=(245,240,230)
            elif height is not None and y>height:
                color=(55+seed*5,80+seed*3,110)
            else:
                color=(15+seed,24,36+seed*4)
            data.extend(color)
    path.write_bytes(f"P6\n{w} {h}\n255\n".encode()+data)

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg missing")
class TourismIntegration(unittest.TestCase):
    def test_curve_rights_render_qa_review_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"project"
            studio.init(root)
            spec={"schema_version":1,"title":"Synthetic geometry fixture",
                  "width":160,"height":96,"fps":12,"target_duration":8,
                  "shots":[],"audio":None,"narration_mode":"none","caption_mode":"subtitles",
                  "captions":[{"start":.1,"end":1.8,"text":"形"}],"audio_tracks":[]}
            p=promo.read(root)
            p.update(destination="Fixture city",audience_promise="fixture",
                     visual_mechanism="fixture",reference_breakdown="fixture",
                     visual_bible_evidence="fixture")
            p["proof"].update(file="assets/proof.mp4",duration=6,approved=True,by="TEST FIXTURE",evidence="synthetic")
            p["selection"].update(approved=True,by="TEST FIXTURE",evidence="synthetic")
            film.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=gray:s=160x96:r=12:d=6",
                      "-c:v","libx264","-pix_fmt","yuv420p",root/"assets/proof.mp4"])
            d=citycurve.read(root)
            d.update(city=p["destination"],identity="fixture",distinctiveness="fixture",research="fixture")
            d["approval"].update(approved=True,by="TEST FIXTURE",evidence="synthetic")
            for i,(item,pts) in enumerate(zip(d["alternatives"],[ARC,[[.1,.7],[.5,.7],[.9,.1]],[[.1,.2],[.5,.8],[.9,.2]]])):
                item.update(points=pts,origin="fixture",reason="fixture",decision="selected" if i==0 else "rejected")
            rights={"schema_version":1,"intended_use":"synthetic test","disclosure":"synthetic geometry",
                    "font_rights":"fixture","assets":[]}
            for i,cat in enumerate(citycurve.CATEGORIES):
                sid=f"S{i}"
                candidates=[]
                for j in range(3 if i<3 else 2):
                    path=f"assets/{sid}_{j}.ppm"
                    fixture_image(root/path,ARC,i*3+j)
                    candidates.append(dict(file=path,treatment="fixture",decision="selected" if j==0 else "rejected",reason="fixture"))
                source=candidates[0]["file"]
                spec["shots"].append(dict(id=sid,source=source,kind="still",duration=2,fit="cover",
                     curve_frame=dict(source=ARC,target=ARC),reality_mode="stylized_transition",
                     artistic_changes="synthetic",local_invariants="fixture"))
                p["shots"].append(dict(id=sid,category=cat,subject=cat,local_evidence="fixture",
                     visual_design="fixture",narrative_function="fixture",motion_reason="fixture",source_rights="fixture",
                     method="procedural",shot_size=["macro","medium","wide","close"][i],hero=i<3,
                     production_task="fixture",protected_features="fixture",candidates=candidates))
                d["research_examples"].append(dict(category=cat,subject=cat,reference="fixture",relationship="fixture"))
                d["shots"].append(dict(id=sid,mode="follow",reason="fixture",feature="visible contour",source_points=ARC))
                rights["assets"].append(dict(file=source,kind="own_procedural",source="fixture script",
                     permission="fixture",evidence="fixture",attribution="fixture",cleared=True))
                if i:
                    p["cuts"].append(dict(type="match" if i==1 else "contrast",**{"from":f"S{i-1}","to":sid},
                         reason="fixture",feature="visible contour",out_anchor=[.5,.2],in_anchor=[.5,.2],
                         out_frame=f"assets/S{i-1}_0.ppm",in_frame=source))
            for name,data in (("timeline",spec),("promo",p),("city_dna",d),("rights",rights)):
                film.save(data,root/(name+".json"))
            design=studio.read(root/"design.json")
            design["profile"]="tourism"
            c=design["concept"]
            c.update(question="fixture",selected="A",originality_evidence="fixture")
            c["dimensions"]={k:"fixture" for k in studio.DIMENSIONS}
            for i,x in enumerate(c["alternatives"]):
                x.update(mechanism=f"fixture {i}",necessity_test="fixture",counterfactual="fixture",
                         decision="selected" if i==0 else "rejected",reason="fixture")
            design["visual"]={k:"fixture" for k in studio.VISUAL}
            design["facts_and_rights"]="fixture"
            design["finish_design"]={k:"fixture" for k in studio.finish.FINISH_DESIGN}
            design["human_direction"]={"approved":True,"by":"TEST FIXTURE","evidence":"fixture"}
            design["shots"]=[dict(id=s["id"],**{k:"fixture" for k in studio.SHOT_FIELDS}) for s in spec["shots"]]
            film.save(design,root/"design.json")
            studio.render(root)
            q=studio.qa(root)
            self.assertEqual(q["status"],"pass")
            self.assertEqual(len(q["city_curve_frames"]),12)
            self.assertEqual(len(q["actual_match_cuts"]),1)
            self.assertAlmostEqual(q["city_curve_plan"]["coverage"],1)
            r=studio.read(root/"review.json")
            r.update(bindings=q["bindings"],qa_sha256=q["qa_sha256"],reviewer="TEST FIXTURE",
                     approved=True,viewed_full=True,sound_reviewed=True,
                     rights_and_facts_evidence="fixture",risk_disposition="intentional still frames")
            for x in r["scores"].values():
                x.update(score=9,evidence="fixture")
            for group in ("vetoes","finish_review","promo_review"):
                for x in r[group].values():
                    x.update(status="pass",evidence="fixture")
            r["actual_match_review"]=[dict(**{"from":"S0","to":"S1"},out_anchor=[.5,.2],in_anchor=[.5,.2],evidence="fixture")]
            r["city_curve_review"]=[dict(shot=x["shot"],index=x["index"],points=ARC,evidence="known synthetic contour") for x in q["city_curve_frames"]]
            # A final-frame contour mismatch must block release.
            r["city_curve_review"][0]["points"]=[[.1,.5],[.5,.5],[.9,.5]]
            film.save(r,root/"review.json")
            with self.assertRaisesRegex(ValueError,"Final rendered city contour mismatch"):
                studio.review(root)
            r["city_curve_review"][0]["points"]=ARC
            film.save(r,root/"review.json")
            self.assertEqual(studio.review(root)["score"],90)
            studio.release(root)
            self.assertTrue((root/"output/final.mp4").exists())
