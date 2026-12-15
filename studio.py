"""SIRAN V2: design evidence, reference analysis, QA, human review and release."""
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
from fractions import Fraction
from datetime import datetime, timezone
from pathlib import Path

import film
import finish
import promo
import citycurve
import rights

WEIGHTS = {"thought":15,"originality":15,"aesthetics":15,"composition":10,
           "material":10,"culture":10,"cinema":10,"emotion":5,"sound":5,"technical":5}
TOURISM_WEIGHTS = {"aesthetics":25,"originality":20,"composition":20,"culture":15,
                   "cinema":6,"emotion":4,"material":5,"technical":5}
VETOES = ("facts","physics","ai_artifacts","derivative_mechanism","rights","continuity")
VISUAL = ("color_script","composition","materials","lighting","identity_continuity",
          "camera","editing","sound","keyframe_evidence")
DIMENSIONS = ("spirit","medium","principle","mechanism","culture","form")
SHOT_FIELDS = ("purpose","composition","camera","start_end","transition",
               "continuity","sound","source_rights","acceptance")
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def require(value, label):
    if not isinstance(value,str) or not value.strip() or value.strip().lower() in (
        "pending","todo","tbd","n/a","待填写","待定","未审核","无"):
        raise ValueError("Missing evidence: "+label)
    return value.strip()

def approved(data,label):
    if data.get("approved") is not True:
        raise ValueError(label+" requires explicit human approval")

def init(root):
    film.init(root)
    promo.init(root)
    citycurve.init(root)
    rights.init(root)
    for name in ("design.json","review.json","feedback.json"):
        target=root/name
        if not target.exists():
            shutil.copyfile(film.ROOT/"templates"/name,target)

def design(root):
    spec=film.load(root)
    film.validate(root,spec,False)
    d=read(root/"design.json")
    if d.get("schema_version")!=2 or d.get("profile") not in ("art","tourism","knowledge","brand"):
        raise ValueError("Invalid design schema or profile")
    c=d["concept"]
    require(c.get("question"),"concept question")
    for k in DIMENSIONS:
        require(c["dimensions"].get(k),"dimension "+k)
    candidates=c["alternatives"]
    if len(candidates)<3:
        raise ValueError("At least three distinct alternatives required")
    ids=set()
    mechanisms=set()
    selected=[]
    for x in candidates:
        cid=require(x.get("id"),"alternative id")
        mech=require(x.get("mechanism"),cid+" mechanism")
        if cid in ids or mech.casefold() in mechanisms:
            raise ValueError("Duplicate alternative ID or mechanism")
        ids.add(cid)
        mechanisms.add(mech.casefold())
        for k in ("necessity_test","counterfactual","reason"):
            require(x.get(k),cid+" "+k)
        if x.get("decision")=="selected":
            selected.append(cid)
        elif x.get("decision")!="rejected":
            raise ValueError("Every alternative needs selected/rejected decision")
    if selected!=[c.get("selected")]:
        raise ValueError("Exactly one consistent selected concept required")
    require(c.get("originality_evidence"),"originality comparison")
    for k in VISUAL:
        require(d["visual"].get(k),"visual "+k)
    require(d.get("facts_and_rights"),"facts and rights")
    expected=[s["id"] for s in spec["shots"]]
    if [s.get("id") for s in d["shots"]]!=expected:
        raise ValueError("Design shot IDs/order must match timeline")
    for s in d["shots"]:
        for k in SHOT_FIELDS:
            require(s.get(k),s["id"]+" "+k)
    if spec.get("narration_mode") is not None:
        for k in finish.FINISH_DESIGN:
            require(d.get("finish_design",{}).get(k),"finish design "+k)
    a=d["human_direction"]
    approved(a,"Design")
    require(a.get("by"),"design approver")
    require(a.get("evidence"),"design approval evidence")
    if d["profile"]=="tourism":
        promo.validate(root,spec,False)
        citycurve.validate(root,spec,promo.read(root),False)
        rights.validate(root,spec,False)
    return {"status":"complete","shots":len(expected),
            "note":"Evidence fields present; content and artistry not automatically verified."}

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as fd:
        for block in iter(lambda:fd.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()

def inputs(root):
    spec=film.load(root)
    names=finish.asset_names(spec)
    d=read(root/"design.json")
    extra={}
    if d["profile"]=="tourism":
        promo.validate(root,spec,True)
        names.update(promo.asset_names(root))
        citycurve.validate(root,spec,promo.read(root),True)
        rights.validate(root,spec,True)
        names.update(row["file"] for row in rights.read(root)["assets"])
        for name in ("promo","city_dna","rights"):
            extra[name]=digest(root/(name+".json"))
    return {"timeline":digest(root/"timeline.json"),
            "design":digest(root/"design.json"),
            "assets":{n:digest(film.asset(root,n)) for n in sorted(names)},**extra}

def bindings(root):
    return dict(inputs(root),preview=digest(root/"output"/"preview.mp4"))

def render(root):
    design(root)
    before=inputs(root)
    out=root/"output"
    manifest=out/"render.json"
    if manifest.exists():
        raise ValueError("Archive render.json and preview.mp4 before a new render")
    film.render(root)
    current=bindings(root)
    if {k:v for k,v in current.items() if k!="preview"}!=before:
        raise ValueError("Inputs changed during render; archive preview and rerun")
    report={"schema_version":2,"bindings":current,"rendered_at":datetime.now(timezone.utc).isoformat()}
    film.save(report,manifest)
    return report

def reference(path,out):
    out.mkdir(parents=True,exist_ok=True)
    if (out/"reference.json").exists():
        raise ValueError("Reference report already exists; use a new output directory")
    info=film.analyze(path,.30)
    dur=float(info["metadata"]["format"]["duration"])
    if not math.isfinite(dur) or dur<=0:
        raise ValueError("Reference duration unavailable")
    boundaries=[0]+sorted(set(t for t in info["candidate_cut_seconds"] if 0<t<dur))+[dur]
    mids=[(a+b)/2 for a,b in zip(boundaries,boundaries[1:])]
    # Evenly sample up to twelve intervals across the whole film.
    indices=sorted({round(i*(len(mids)-1)/max(1,min(12,len(mids))-1))
                    for i in range(min(12,len(mids)))})
    samples=[]
    for i,idx in enumerate(indices):
        t=mids[idx]
        frame=out/f"frame_{i:02d}.png"
        film.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",path,
                  "-frames:v","1","-vf","scale=640:-2","-threads","1",frame])
        # Small RGB sample, direct subprocess bytes (not text).
        p=subprocess.run(["ffmpeg","-v","error","-i",str(frame),"-vf","scale=64:64",
                          "-frames:v","1","-pix_fmt","rgb24","-threads","1","-f","rawvideo","-"],
                         capture_output=True,check=True)
        if len(p.stdout)!=64*64*3:
            raise ValueError("Unexpected RGB sample size")
        rgb=[round(sum(p.stdout[k::3])/4096,2) for k in range(3)]
        samples.append({"time":round(t,3),"file":frame.name,"mean_rgb":rgb})
    info["candidate_interval_seconds"]=[round(b-a,3) for a,b in zip(boundaries,boundaries[1:])]
    info["representative_frames"]=samples
    info["note"]="Candidate edits and mean RGB are descriptive only. Inspect frames and listen manually."
    film.save(info,out/"reference.json")
    return info

def qa(root):
    design(root)
    spec=film.load(root)
    film.validate(root,spec)
    p=root/"output"/"preview.mp4"
    before=bindings(root)
    manifest=root/"output"/"render.json"
    if read(manifest).get("bindings")!=before:
        raise ValueError("Preview not bound to current inputs; render again with studio.py render")
    meta=film.probe(p)
    v=next((x for x in meta["streams"] if x["codec_type"]=="video"),None)
    if not v:
        raise ValueError("No video stream")
    a=next((x for x in meta["streams"] if x["codec_type"]=="audio"),None)
    frames=round(spec["target_duration"]*spec["fps"])
    actual_fps=float(Fraction(v["avg_frame_rate"]))
    # Count decoded frames, not just header nb_frames.
    counted=json.loads(film.run(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
                                 "-show_entries","stream=nb_read_frames","-of","json",p]).stdout)
    actual_frames=int(counted["streams"][0]["nb_read_frames"])
    checks={"dimensions":(v["width"],v["height"])==(spec["width"],spec["height"]),
            "fps":abs(actual_fps-spec["fps"])<.001,
            "frames":actual_frames==frames,
            "audio_presence":bool(a)==finish.has_audio(spec),
            "duration":abs(float(v.get("duration",meta["format"]["duration"]))-spec["target_duration"])<=1/spec["fps"]}
    # A complete decode with strict error handling. Warnings below remain candidates.
    p1=film.run(["ffmpeg","-hide_banner","-xerror","-i",p,"-map","0:v:0","-an",
                 "-vf","blackdetect=d=0.15:pix_th=0.1,freezedetect=n=-60dB:d=0.5","-f","null","-"])
    checks["video_decode"]=True
    risks=[line.strip() for line in p1.stderr.splitlines()
           if re.search(r"black_start:|freeze_start:|freeze_end:|freeze_duration:",line)]
    audio_metrics=[]
    if a:
        p2=film.run(["ffmpeg","-hide_banner","-xerror","-i",p,"-map","0:a:0","-vn",
                     "-af","volumedetect","-f","null","-"])
        checks["audio_decode"]=True
        audio_metrics=[line.strip() for line in p2.stderr.splitlines()
                       if "mean_volume:" in line or "max_volume:" in line]
        for line in audio_metrics:
            m=re.search(r"max_volume:\s*(-?[\d.]+)\s*dB",line)
            if m and float(m.group(1))>=-0.1:
                risks.append("Potential audio clipping: "+line)
    after=bindings(root)
    if before!=after:
        raise ValueError("Project changed during QA; rerun")
    report={"schema_version":2,"bindings":after,"checks":checks,
            "actual_frames":actual_frames,"actual_fps":actual_fps,
            "risks":risks,"audio_metrics":audio_metrics,
            "status":"pass" if all(checks.values()) else "fail",
            "note":"Candidates require human interpretation; visual artistry and facts are not measured."}
    if read(root/"design.json")["profile"]=="tourism":
        report["actual_match_cuts"]=promo.cutframes(root)
        report["city_curve_frames"]=citycurve.extract(root,spec)
        report["city_curve_plan"]=citycurve.validate(root,spec,promo.read(root),True)
        report["rights_plan"]=rights.validate(root,spec,True)
    report["render_sha256"]=digest(manifest)
    report_path=root/"output"/"qa.json"
    film.save(report,report_path)
    return dict(report,qa_sha256=digest(report_path))

def review(root):
    design(root)
    film.validate(root,film.load(root))
    qa_path=root/"output"/"qa.json"
    q=read(qa_path)
    r=read(root/"review.json")
    current=bindings(root)
    expected_checks={"dimensions","fps","frames","audio_presence","duration","video_decode"}
    if finish.has_audio(film.load(root)):
        expected_checks.add("audio_decode")
    checks=q.get("checks",{})
    if q.get("schema_version")!=2 or q.get("status")!="pass" or set(checks)!=expected_checks or not all(v is True for v in checks.values()):
        raise ValueError("Technical QA missing or failed")
    manifest=root/"output"/"render.json"
    if read(manifest).get("bindings")!=current or q.get("render_sha256")!=digest(manifest):
        raise ValueError("Render manifest stale or missing")
    if r.get("qa_sha256")!=digest(qa_path):
        raise ValueError("Review must bind exact QA report hash")
    if q.get("bindings")!=current or r.get("bindings")!=current:
        raise ValueError("Stale bindings: rerun QA and human review on current version")
    if r.get("schema_version")!=2:
        raise ValueError("Unsupported review schema")
    approved(r,"Final review")
    require(r.get("reviewer"),"human reviewer")
    if r.get("viewed_full") is not True or r.get("sound_reviewed") is not True:
        raise ValueError("Full viewing and sound/silence review required")
    require(r.get("rights_and_facts_evidence"),"rights and factual review")
    if q.get("risks"):
        require(r.get("risk_disposition"),"QA risk disposition")
    score=0
    is_tourism=read(root/"design.json")["profile"]=="tourism"
    weights=TOURISM_WEIGHTS if is_tourism else WEIGHTS
    for k,w in weights.items():
        item=r["scores"][k]
        v=film.number(item.get("score"),k)
        if not 6<=v<=10:
            raise ValueError("Dimension below floor or above 10: "+k)
        require(item.get("evidence"),k+" scoring evidence")
        score+=v*w/10
    for k in VETOES:
        item=r["vetoes"][k]
        if item.get("status")!="pass":
            raise ValueError("Veto unresolved: "+k)
        require(item.get("evidence"),k+" veto evidence")
    if film.load(root).get("narration_mode") is not None:
        for k in finish.FINISH_REVIEW:
            item=r.get("finish_review",{}).get(k,{})
            if item.get("status")!="pass":
                raise ValueError("Finishing review unresolved: "+k)
            require(item.get("evidence"),"finishing evidence "+k)
    if read(root/"design.json")["profile"]=="tourism":
        promo.verify_final_cuts(root,q,r)
        citycurve.final_check(root,film.load(root),q,r)
        for k in ("destination_coverage","hero_quality","visual_match","reference_standard","visitor_desire",
                  "city_identity","artistic_reconstruction","original_production","rights_disclosure"):

            item=r.get("promo_review",{}).get(k,{})
            if item.get("status")!="pass":
                raise ValueError("Premium tourism review unresolved: "+k)
            require(item.get("evidence"),"tourism evidence "+k)
    if score<85:
        raise ValueError(f"Weighted score below 85: {score:.2f}")
    return {"status":"human_review_gate_pass","score":round(score,2),
            "bindings":current,"review_sha256":digest(root/"review.json"),
            "qa_sha256":digest(qa_path),
            "note":"Checks recorded human approval, not authenticity or objective artistic merit."}

def release(root):
    result=review(root)
    out=root/"output"
    final=out/"final.mp4"
    receipt=out/"release.json"
    if final.exists() or receipt.exists():
        raise ValueError("Existing release; archive final and receipt first")
    # Recheck file hashes after copying, then create exclusive output.
    created=False
    receipt_created=False
    try:
        with final.open("xb") as dst:
            created=True
            with (out/"preview.mp4").open("rb") as src:
                shutil.copyfileobj(src,dst)
        if digest(final)!=result["bindings"]["preview"] or review(root)!=result:
            raise ValueError("Project changed during release")
        result["final_sha256"]=digest(final)
        result["released_at"]=datetime.now(timezone.utc).isoformat()
        with receipt.open("x",encoding="utf-8") as fd:
            receipt_created=True
            json.dump(result,fd,ensure_ascii=False,indent=2)
        return result
    except Exception:
        if created:
            final.unlink(missing_ok=True)
        if receipt_created:
            receipt.unlink(missing_ok=True)
        raise

def feedback(root,store=None):
    data=read(root/"feedback.json")
    approved(data,"Feedback")
    for k in ("reviewer","case_id","reason","evidence","scope","candidate_rule","counterexample"):
        require(data.get(k),k)
    if data.get("decision") not in ("accept","reject","revise"):
        raise ValueError("Feedback decision must be accept/reject/revise")
    path=store or film.ROOT/".siran"/"preferences.jsonl"
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if json.loads(line)["case_id"]==data["case_id"]:
                raise ValueError("Duplicate feedback case ID")
    data["recorded_at"]=datetime.now(timezone.utc).isoformat()
    with path.open("a",encoding="utf-8") as fd:
        fd.write(json.dumps(data,ensure_ascii=False)+"\n")
    return {"status":"recorded","case_id":data["case_id"],"store":str(path)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    for cmd in ("init","design","render","qa","review","release","feedback"):
        s=sub.add_parser(cmd)
        s.add_argument("project",type=Path)
    r=sub.add_parser("reference")
    r.add_argument("video",type=Path)
    r.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="init":
            init(a.project)
            print("Project initialized; fill evidence before approval.")
        elif a.cmd=="reference":
            info=reference(a.video,a.out)
            print(f"Reference frames: {len(info['representative_frames'])}")
        else:
            film.save(globals()[a.cmd](a.project))
    except (ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError,subprocess.CalledProcessError) as e:
        p.exit(1,f"Error: {e}\n")

if __name__=="__main__":
    main()
