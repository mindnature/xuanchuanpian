import shutil
import tempfile
import unittest
from pathlib import Path
import film
import finish

class FinishTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        film.init(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_template(self):
        s=film.load(self.root)
        self.assertEqual(s["narration_mode"],"none")
        film.validate(self.root,s,False)

    def test_voice_opt_in(self):
        s=film.load(self.root)
        s["audio_tracks"]=[{"id":"v","role":"voice","source":"assets/voice.wav","duration":2}]
        with self.assertRaises(ValueError):
            film.validate(self.root,s,False)
        s["narration_mode"]="voiceover"
        film.validate(self.root,s,False)

    def test_anchor_crop_geometry(self):
        shot={"frame_anchor":{"source":[.55,.5],"target":[.5,.5],"zoom":1.25}}
        result=finish.anchor_crop(shot,320,480,320,480)
        self.assertAlmostEqual(result["actual_anchor"][0],.5,delta=.005)
        self.assertAlmostEqual(result["actual_anchor"][1],.5,delta=.005)
        shot["frame_anchor"]["source"]=[0,0]
        with self.assertRaises(ValueError):
            finish.anchor_crop(shot,320,480,320,480)

    def test_bad_grade_caption_and_ai_source(self):
        s=film.load(self.root)
        s["shots"][0]["grade"]["contrast"]=3
        with self.assertRaises(ValueError):
            film.validate(self.root,s,False)
        s=film.load(self.root)
        s["captions"][1]["start"]=3
        with self.assertRaises(ValueError):
            film.validate(self.root,s,False)
        s=film.load(self.root)
        s["shots"][0]["enhancement"]={"method":"ai_retouch","original_source":s["shots"][0]["source"]}
        with self.assertRaises(ValueError):
            film.validate(self.root,s,False)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg missing")
    def test_actual_caption_grade_zoom_and_stems(self):
        r=self.root
        film.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=320x480:r=24","-frames:v","1","-threads","1",r/"assets"/"still.png"])
        for i,freq in enumerate((330,440)):
            film.run(["ffmpeg","-v","error","-f","lavfi","-i",f"sine=frequency={freq}:duration=2",r/"assets"/f"a{i}.wav"])
        s={"schema_version":1,"title":"Synthetic V2.1 fixture","width":320,"height":480,"fps":24,"target_duration":2,
           "shots":[{"id":"T","kind":"still","source":"assets/still.png","fit":"cover","duration":2,
                     "grade":{"contrast":1.05,"warmth":.02,"denoise":.3,"sharpen":.2},
                     "motion":{"start_zoom":1,"end_zoom":1.08}}],
           "audio":None,"narration_mode":"none","caption_mode":"subtitles",
           "captions":[{"start":.25,"end":1.75,"text":"千年回响"}],
           "audio_tracks":[{"id":"a","role":"music","source":"assets/a0.wav","duration":2,"gain_db":-8},
                           {"id":"b","role":"ambience","source":"assets/a1.wav","start":.5,"duration":1.5,"fade_in":.2,"fade_out":.2,"gain_db":-12}]}
        film.save(s,r/"timeline.json")
        film.render(r)
        p=film.probe(r/"output"/"preview.mp4")
        v=next(x for x in p["streams"] if x["codec_type"]=="video")
        a=next(x for x in p["streams"] if x["codec_type"]=="audio")
        self.assertEqual(int(v["nb_frames"]),48)
        self.assertEqual(a["sample_rate"],"48000")
        self.assertEqual((v["width"],v["height"]),(320,480))
        # Decode actual rendered audio and video.
        film.run(["ffmpeg","-v","error","-xerror","-i",r/"output"/"preview.mp4","-f","null","-"])

if __name__=="__main__":
    unittest.main()
