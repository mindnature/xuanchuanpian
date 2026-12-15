"""Premium destination-film production gates and candidate previews.

This validates declared coverage, selected assets, visual proof and cut annotations.
It does not recognize scenes, judge artistic quality or generate AI imagery.
"""
import argparse
import html
import hashlib
import json
import math
import shutil
from pathlib import Path
import film

CATEGORIES=("nature","heritage","food","living_culture")
METHODS=("photography","ai_retouch","ai_generated","procedural","3d","composite")
HERO_METHODS=set(METHODS)-{"photography"}
SHOTS=("macro","close","medium","wide","aerial")
MIN_SHARE={"nature":.12,"heritage":.15,"food":.12,"living_culture":.12}

def req(v,label):
    if not isinstance(v,str) or not v.strip() or v.strip().lower() in ("pending","todo","tbd","待定","待填写"):
        raise ValueError("Missing "+label)
    return v.strip()

def approve(a,label):
    if a.get("approved") is not True:
        raise ValueError(label+" requires human approval")
    req(a.get("by"),label+" reviewer")
    req(a.get("evidence"),label+" evidence")

def read(root):
    return json.loads((root/"promo.json").read_text(encoding="utf-8"))

def init(root):
    p=root/"promo.json"
    if not p.exists():
        shutil.copyfile(film.ROOT/"templates"/"promo.json",p)

def asset_names(root):
    p=read(root)
    names={p["proof"]["file"]}
    for s in p["shots"]:
        for c in s["candidates"]:
            names.add(c["file"])
    for c in p["cuts"]:
        if c["type"]=="match":
            names.update((c["out_frame"],c["in_frame"]))
    return names

def point(p,label):
    if not isinstance(p,list) or len(p)!=2:
        raise ValueError("Expected normalized [x,y] "+label)
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not 0<=x<=1 for x in p):
        raise ValueError("Invalid normalized point "+label)
    return p

def validate(root,spec,check_assets=False):
    p=read(root)
    if p.get("schema_version")!=1:
        raise ValueError("Invalid promo schema")
    if p.get("scope")!="full_destination":
        raise ValueError("Tourism release requires full_destination; separate concept/proof films are not final tourism ads")
    target=spec["target_duration"]
    req(p.get("destination"),"destination")
    req(p.get("audience_promise"),"visitor promise")
    req(p.get("visual_mechanism"),"visual mechanism")
    req(p.get("reference_breakdown"),"reference breakdown: composition, cut rhythm, light/dark and typography")
    req(p.get("visual_bible_evidence"),"visual bible evidence")
    if spec.get("narration_mode") is None:
        raise ValueError("Premium tourism requires explicit narration_mode (none by default)")
    if spec.get("caption_mode")!="subtitles":
        raise ValueError("Premium tourism requires captions")
    proof=p["proof"]
    approve(proof,"Opening visual proof")
    dur=film.number(proof.get("duration"),"proof duration",strict=True)
    if not 6<=dur<=15:
        raise ValueError("Opening proof must be 6–15 seconds")
    proof_path=film.asset(root,proof.get("file"),check_assets)
    if check_assets:
        m=film.probe(proof_path)
        if not any(x["codec_type"]=="video" for x in m["streams"]):
            raise ValueError("Proof must be a playable video")
        if abs(float(m["format"]["duration"])-dur)>.25:
            raise ValueError("Proof duration differs from declared duration")
    approve(p["selection"],"Candidate selection")
    planned=p["shots"]
    ids=[s["id"] for s in spec["shots"]]
    if [s.get("id") for s in planned]!=ids:
        raise ValueError("Promo shot IDs/order must match timeline")
    seconds={k:0. for k in CATEGORIES}
    subjects={k:set() for k in CATEGORIES}
    hero=0
    enhanced=0
    sizes=set()
    runs=[]
    for s,t in zip(planned,spec["shots"]):
        sid=s["id"]
        cat=s.get("category")
        if cat not in CATEGORIES and cat!="other":
            raise ValueError("Invalid primary category: "+sid)
        subject=req(s.get("subject"),sid+" specific subject")
        for k in ("local_evidence","visual_design","narrative_function","motion_reason","source_rights"):
            req(s.get(k),sid+" "+k)
        method=s.get("method")
        size=s.get("shot_size")
        if method not in METHODS or size not in SHOTS:
            raise ValueError("Invalid method or shot size: "+sid)
        sizes.add(size)
        if cat in seconds:
            seconds[cat]+=t["duration"]
            subjects[cat].add(subject.casefold())
        if runs and runs[-1][0]==subject.casefold():
            runs[-1][1]+=t["duration"]
        else:
            runs.append([subject.casefold(),t["duration"]])
        is_hero=s.get("hero") is True
        if is_hero:
            hero+=1
            if method in HERO_METHODS:
                enhanced+=1
        if method in ("ai_retouch","ai_generated","procedural","3d","composite"):
            req(s.get("production_task"),sid+" production task/prompt or scene specification")
            req(s.get("protected_features"),sid+" protected features")
        if method=="ai_retouch" and t.get("enhancement",{}).get("method") not in ("ai_retouch","ai_restoration"):
            raise ValueError("AI retouch requires actual original and enhancement provenance: "+sid)
        candidates=s.get("candidates",[])
        if len(candidates)<(3 if is_hero else 2):
            raise ValueError("Insufficient actual candidates: "+sid)
        files=set()
        hashes=set()
        chosen=[]
        for c in candidates:
            src=c.get("file")
            a=film.asset(root,src,check_assets)
            if a in files:
                raise ValueError("Duplicate candidate file: "+sid)
            files.add(a)
            req(c.get("treatment"),sid+" candidate treatment")
            req(c.get("reason"),sid+" candidate comparison")
            if c.get("decision")=="selected":
                chosen.append(a)
            elif c.get("decision")!="rejected":
                raise ValueError("Candidate needs selected/rejected: "+sid)
            if check_assets:
                if not any(x["codec_type"]=="video" for x in film.probe(a)["streams"]):
                    raise ValueError("Candidate must be image/video: "+sid)
                h=hashlib.sha256()
                with a.open("rb") as fd:
                    for block in iter(lambda:fd.read(1024*1024),b""):
                        h.update(block)
                if h.hexdigest() in hashes:
                    raise ValueError("Byte-identical candidate: "+sid)
                hashes.add(h.hexdigest())
        if chosen!=[film.asset(root,t["source"],check_assets)]:
            raise ValueError("Selected candidate must be the actual timeline source: "+sid)
    if target>=30:
        for k,share in MIN_SHARE.items():
            if seconds[k]+1e-6<target*share:
                raise ValueError(f"Insufficient {k}: {seconds[k]:.2f}s, min {target*share:.2f}s")
            if len(subjects[k])<(1 if k=="living_culture" else 2):
                raise ValueError("Insufficient distinct local subjects: "+k)
        if max(d for _,d in runs)>target*.22+1e-6:
            raise ValueError("One consecutive subject dominates; redesign the montage")
    elif any(seconds[k]<=0 for k in CATEGORIES):
        raise ValueError("Short full destination film must still cover all four categories")
    if hero<3 or enhanced<2:
        raise ValueError("Need >=3 designed hero shots, >=2 using actual AI/3D/procedural/composite assets")
    if len(sizes)<3 or not sizes.intersection({"macro","close"}) or not sizes.intersection({"wide","aerial"}):
        raise ValueError("Need deliberate scale contrast (detail to landscape, >=3 shot sizes)")
    cuts=p["cuts"]
    if [(c.get("from"),c.get("to")) for c in cuts]!=list(zip(ids,ids[1:])):
        raise ValueError("Every adjacent cut needs a design")
    matched=0
    jumps=[]
    for c in cuts:
        label=c["from"]+" -> "+c["to"]
        req(c.get("reason"),label+" cut reason")
        if c.get("type") not in ("match","contrast","action","narrative","breath"):
            raise ValueError("Invalid cut type")
        if c["type"]=="match":
            a=point(c.get("out_anchor"),label+" outgoing")
            b=point(c.get("in_anchor"),label+" incoming")
            for k in ("out_frame","in_frame"):
                path=film.asset(root,c.get(k),check_assets)
                if check_assets and not any(x["codec_type"]=="video" for x in film.probe(path)["streams"]):
                    raise ValueError("Cut annotation must reference visual frame")
            req(c.get("feature"),label+" matched feature")
            jump=math.hypot(a[0]-b[0],a[1]-b[1])
            if jump>.045:
                raise ValueError(f"Annotated match anchor jump {jump:.3f} > .045: {label}")
            jumps.append(round(jump,4))
            matched+=1
    if matched<min(3,max(1,len(cuts)//4)):
        raise ValueError("Need more designed and annotated visual match cuts")
    return {"status":"planning_gate_pass","seconds":seconds,"subjects":{k:sorted(v) for k,v in subjects.items()},
            "hero_shots":hero,"non_raw_hero_shots":enhanced,"match_anchor_jumps":jumps,
            "note":"Checks declared subject labels and evidence; human visual review required. No automated semantic/aesthetic certification."}

def gallery(root):
    """Make a local candidate gallery from actual image/video assets, not placeholders."""
    p=read(root)
    out=root/"output"/"candidate_gallery"
    out.mkdir(parents=True,exist_ok=True)
    blocks=[]
    for i,s in enumerate(p["shots"]):
        cards=[]
        for j,c in enumerate(s.get("candidates",[])):
            path=film.asset(root,c["file"])
            m=film.probe(path)
            if not any(x["codec_type"]=="video" for x in m["streams"]):
                raise ValueError("No visual candidate")
            name=f"{i:03d}_{j:03d}.jpg"
            film.run(["ffmpeg","-v","error","-y","-i",path,"-frames:v","1","-vf",
                      "scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2",
                      "-threads","1",out/name])
            esc=html.escape
            cards.append(f'<article><img src="{name}" alt="candidate"><p>{esc(c["file"])}</p><p>{esc(c.get("treatment",""))} · {esc(c.get("decision","pending"))}</p><p>{esc(c.get("reason",""))}</p></article>')
        blocks.append(f'<h2>{html.escape(s["id"])} · {html.escape(s.get("subject",""))}</h2><section>{"".join(cards)}</section>')
    page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>SIRAN Candidate Gallery</title>
<style>body{background:#171717;color:#f2f0eb;font:16px system-ui;margin:32px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}article{background:#272727;padding:12px}img{width:100%;height:auto}p{overflow-wrap:anywhere}h2{margin-top:40px}</style>
<h1>候选素材对照</h1><p>首帧预览，视频必须另行完整观看；人工修改 promo.json 的选择、理由与审批。</p>"""
    (out/"index.html").write_text(page+"".join(blocks)+"</html>",encoding="utf-8")
    return str(out/"index.html")

def cutframes(root):
    """Extract exact decoded frame before/after each declared match cut from preview."""
    spec=film.load(root)
    p=read(root)
    fps=spec["fps"]
    cuts={c["from"]:c for c in p["cuts"] if c["type"]=="match"}
    elapsed=0
    frames=[]
    pairs=[]
    for s in spec["shots"][:-1]:
        elapsed+=round(s["duration"]*fps)
        if s["id"] in cuts:
            c=cuts[s["id"]]
            frames.extend((elapsed-1,elapsed))
            pairs.append({"from":c["from"],"to":c["to"],"out_index":elapsed-1,"in_index":elapsed})
    if not frames:
        return []
    out=root/"output"/"cutframes"
    out.mkdir(parents=True,exist_ok=True)
    pred="+".join(f"eq(n\\,{i})" for i in frames)
    film.run(["ffmpeg","-v","error","-y","-i",root/"output"/"preview.mp4","-vf",
              "select="+pred+",scale=960:-2","-vsync","vfr","-start_number","0","-threads","1",out/"cut_%03d.png"])
    for i,pair in enumerate(pairs):
        for k,n in (("out_file",2*i),("in_file",2*i+1)):
            path=out/f"cut_{n:03d}.png"
            if not path.is_file():
                raise ValueError("Cut frame extraction failed")
            pair[k]=str(path.relative_to(root))
            pair[k+"_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    return pairs

def verify_final_cuts(root,q,r):
    actual=q.get("actual_match_cuts",[])
    provided=r.get("actual_match_review",[])
    if not actual or [(x["from"],x["to"]) for x in provided]!=[(x["from"],x["to"]) for x in actual]:
        raise ValueError("Human annotations required on actual rendered cutframes")
    for a,b in zip(actual,provided):
        for key in ("out_file","in_file"):
            path=film.asset(root,a[key])
            if hashlib.sha256(path.read_bytes()).hexdigest()!=a[key+"_sha256"]:
                raise ValueError("Actual cut frame changed; rerun QA")
        x=point(b.get("out_anchor"),"actual outgoing")
        y=point(b.get("in_anchor"),"actual incoming")
        if math.hypot(x[0]-y[0],x[1]-y[1])>.045:
            raise ValueError("Actual rendered match anchor jump too large")
        req(b.get("evidence"),"actual match feature and visual judgment")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="cmd",required=True)
    for cmd in ("init","check","gallery"):
        a=s.add_parser(cmd)
        a.add_argument("project",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="init":
            init(a.project)
        elif a.cmd=="gallery":
            print(gallery(a.project))
        else:
            film.save(validate(a.project,film.load(a.project),True))
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:
        p.exit(1,f"Error: {e}\n")

if __name__=="__main__":
    main()
