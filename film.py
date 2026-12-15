"""SIRAN Film Studio local CLI. Python standard library + FFmpeg."""
import argparse
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import finish

ROOT = Path(__file__).resolve().parent

def run(args, cwd=None):
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=cwd)
    if p.returncode:
        raise ValueError(p.stderr[-4000:] or f"Command failed: {args[0]}")
    return p

def probe(path):
    return json.loads(run(["ffprobe", "-v", "error", "-show_format",
                           "-show_streams", "-of", "json", path]).stdout)

def save(data, path=None):
    s = json.dumps(data, indent=2, ensure_ascii=False)
    if path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(s+"\n", encoding="utf-8")
    else:
        print(s)

def asset(root, name, check=True):
    if not isinstance(name, str) or not name:
        raise ValueError("Missing source path")
    p = (root / name).resolve()
    if not p.is_relative_to(root.resolve()):
        raise ValueError(f"Asset must be within project: {name}")
    if check and not p.is_file():
        raise ValueError(f"Missing asset: {name}")
    return p

def number(v, label, minimum=0, strict=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{label} must be a finite number")
    if v < minimum or (strict and v == minimum):
        raise ValueError(f"Invalid {label}: {v}")
    return v

def validate(root, spec, check_assets=True):
    if spec.get("schema_version") != 1:
        raise ValueError("Unsupported schema_version")
    for k in ("width", "height", "fps"):
        v = spec.get(k)
        if type(v) is not int or v <= 0 or (k != "fps" and v % 2):
            raise ValueError(f"{k}: positive integer required, dimensions must be even")
    fps = spec["fps"]
    shots = spec.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("At least one shot is required")
    ids, total = set(), 0
    for s in shots:
        sid = s.get("id")
        if not isinstance(sid, str) or not sid or sid in ids:
            raise ValueError("Shot IDs must be nonempty and unique")
        ids.add(sid)
        if s.get("kind") not in ("still", "video"):
            raise ValueError(f"{sid}: import procedural or 3D shots as video")
        if s.get("fit", "contain") not in ("contain", "cover"):
            raise ValueError(f"{sid}: invalid fit")
        d = number(s.get("duration"), "duration", strict=True)
        if abs(d*fps-round(d*fps)) > 1e-6:
            raise ValueError(f"{sid}: duration must align with output frames")
        start = number(s.get("in", 0), "in")
        if s["kind"] == "still" and start:
            raise ValueError(f"{sid}: still cannot have an in-point")
        p = asset(root, s.get("source"), check_assets)
        if check_assets and s["kind"] == "video":
            data = probe(p)
            stream = next((x for x in data["streams"] if x["codec_type"] == "video"), None)
            if not stream:
                raise ValueError(f"{sid}: no video stream")
            length = stream.get("duration") or data["format"].get("duration")
            if length not in (None, "N/A") and start+d > float(length)+1e-6:
                raise ValueError(f"{sid}: source is shorter than selected range")
        total += d
    target = number(spec.get("target_duration"), "target_duration", strict=True)
    if abs(total-target) > 1e-6:
        raise ValueError(f"Shot total {total} does not equal target {target}")
    audio = spec.get("audio")
    if audio is not None:
        ap = asset(root, audio.get("source"), check_assets)
        volume = number(audio.get("volume", 1), "audio volume")
        if volume > 2:
            raise ValueError("audio volume must be between 0 and 2")
        if check_assets and not any(x["codec_type"] == "audio" for x in probe(ap)["streams"]):
            raise ValueError("No audio stream in audio source")
    finish.validate(root,spec,check_assets,asset,probe)
    return {"shots": len(shots), "duration": total, "status": "valid"}

def load(root):
    return json.loads((root/"timeline.json").read_text(encoding="utf-8"))

def init(root):
    root.mkdir(parents=True, exist_ok=True)
    for name in ("assets", "output", "versions"):
        (root/name).mkdir(exist_ok=True)
    for name in ("brief.md", "timeline.json", "review.md"):
        dst = root/name
        if not dst.exists():
            shutil.copyfile(ROOT/"templates"/name, dst)

def render(root):
    root = root.resolve()
    spec = load(root)
    validate(root, spec)
    w,h,fps = (spec[k] for k in ("width","height","fps"))
    out = root/"output"/"preview.mp4"
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        raise ValueError("preview.mp4 exists; archive it under versions/ before rendering again")
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        tmp = Path(td)
        for i,s in enumerate(spec["shots"]):
            p = asset(root,s["source"])
            source_size=None
            if "frame_anchor" in s or "curve_frame" in s:
                stream=next(x for x in probe(p)["streams"] if x["codec_type"]=="video")
                source_size=(stream["width"],stream["height"])
            vf = finish.video_filter(s,w,h,fps,source_size)
            inp = ["-loop","1","-framerate",str(fps)] if s["kind"]=="still" else ["-ss",str(s.get("in",0))]
            run(["ffmpeg","-hide_banner","-v","error","-y",*inp,"-i",p,
                 "-map","0:v:0","-an","-vf",vf,"-frames:v",str(round(s["duration"]*fps)),
                 "-c:v","libx264","-preset","fast","-crf","19",tmp/f"{i:04d}.mp4"])
            actual = probe(tmp/f"{i:04d}.mp4")
            v = next(x for x in actual["streams"] if x["codec_type"]=="video")
            if int(v.get("nb_frames",0)) != round(s["duration"]*fps):
                raise ValueError(f"Frame count mismatch in {s['id']}")
        listing = tmp/"concat.txt"
        listing.write_text("".join(f"file '{i:04d}.mp4'\n" for i in range(len(spec["shots"]))),encoding="utf-8")
        args = ["ffmpeg","-hide_banner","-v","error","-y","-f","concat","-safe","1","-i",listing]
        audio = spec.get("audio")
        if spec.get("audio_tracks"):
            inputs,mix=finish.audio_arguments(spec,root,asset)
            args += inputs+mix
        elif audio:
            args += ["-i",asset(root,audio["source"]),"-map","0:v:0","-map","1:a:0",
                     "-af",f"volume={audio.get('volume',1)},apad","-c:a","aac","-b:a","192k",
                     "-t",str(spec["target_duration"])]
        else:
            args += ["-map","0:v:0","-an"]
        if spec.get("captions"):
            finish.write_ass(spec,tmp/"captions.ass")
            args += ["-vf","subtitles=captions.ass","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p"]
        else:
            args += ["-c:v","copy"]
        run([*args,"-movflags","+faststart",tmp/"final.mp4"],cwd=tmp)
        (tmp/"final.mp4").replace(out)
    print(out)

def analyze(path, threshold):
    number(threshold,"threshold",0,True)
    if threshold > 1:
        raise ValueError("threshold must be <= 1")
    p = run(["ffmpeg","-hide_banner","-i",path,"-an","-vf",
             f"select=gt(scene\\,{threshold}),showinfo","-f","null","-"])
    times = [float(x) for x in re.findall(r"pts_time:([0-9.eE+-]+)",p.stderr)]
    return {"source":str(path),"threshold":threshold,"candidate_cut_seconds":times,
            "metadata":probe(path),"note":"Scene changes are candidates, not verified edit boundaries."}

def demo(root):
    if (root/"timeline.json").exists():
        raise ValueError("Demo requires a new project directory")
    init(root)
    for i,c in enumerate(("navy","teal")):
        run(["ffmpeg","-v","error","-f","lavfi","-i",f"color=c={c}:s=360x640:r=24:d=2",
             "-c:v","libx264","-pix_fmt","yuv420p",root/"assets"/f"demo{i}.mp4"])
    spec={"schema_version":1,"title":"Technical demo","width":360,"height":640,"fps":24,
          "target_duration":4,"shots":[{"id":f"D{i}","kind":"video","source":f"assets/demo{i}.mp4","duration":2} for i in range(2)],"audio":None}
    save(spec,root/"timeline.json")
    render(root)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("doctor")
    for cmd in ("init","validate","render","demo"):
        q=sub.add_parser(cmd)
        q.add_argument("project",type=Path)
    for cmd in ("analyze","inspect"):
        q=sub.add_parser(cmd)
        q.add_argument("video",type=Path)
        q.add_argument("--out",type=Path)
        if cmd=="analyze":
            q.add_argument("--threshold",type=float,default=.35)
    a=p.parse_args()
    try:
        if a.cmd=="doctor":
            for tool in ("ffmpeg","ffprobe"):
                print(f"{tool}: {shutil.which(tool) or 'MISSING'}")
            if not all(shutil.which(t) for t in ("ffmpeg","ffprobe")):
                raise ValueError("Install FFmpeg and add it to PATH")
            if "libx264" not in run(["ffmpeg","-hide_banner","-encoders"]).stdout:
                raise ValueError("FFmpeg missing libx264")
            filters=run(["ffmpeg","-hide_banner","-filters"]).stdout
            print("libass subtitles: "+("available" if " subtitles " in filters else "MISSING (required for captions)"))
            return
        if a.cmd=="init": init(a.project)
        elif a.cmd=="validate": save(validate(a.project,load(a.project)))
        elif a.cmd=="render": render(a.project)
        elif a.cmd=="demo": demo(a.project)
        elif a.cmd=="analyze": save(analyze(a.video,a.threshold),a.out)
        else: save(probe(a.video),a.out)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        p.exit(1,f"Error: {e}\n")

if __name__=="__main__":
    main()
