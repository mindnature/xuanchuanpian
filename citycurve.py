"""V3 city morphology: annotated polylines, uniform-scale framing, and final-frame QA.
Coordinates are [x,y] fractions of each image. No semantic contour detector.
Metrics use physical pixel geometry normalized by output diagonal.
"""
import argparse
import hashlib
import html
import json
import math
import shutil
from pathlib import Path
import film

SAMPLES=33
MIN_COVERAGE=.70
MAX_RMSE=.035
MAX_TANGENT=25.
MAX_TURN=30.
CATEGORIES=("nature","heritage","food","living_culture")

def need(v,label):
    if not isinstance(v,str) or not v.strip() or v.strip().lower() in ("pending","todo","tbd","待填写","待定"):
        raise ValueError("Missing "+label)
    return v.strip()

def point(p):
    if not isinstance(p,list) or len(p)!=2 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not 0<=x<=1 for x in p):
        raise ValueError("Curve points must be normalized [x,y]")
    return tuple(p)

def polyline(points,w,h):
    if not isinstance(points,list) or not 3<=len(points)<=128:
        raise ValueError("Curve needs 3–128 ordered points")
    xy=[(x*w,y*h) for x,y in map(point,points)]
    lengths=[0.]
    for a,b in zip(xy,xy[1:]):
        d=math.dist(a,b)
        if d<1e-6:
            raise ValueError("Duplicate consecutive curve points")
        lengths.append(lengths[-1]+d)
    if lengths[-1]<.08*math.hypot(w,h):
        raise ValueError("Contour is too short to carry the visual mechanism")
    result=[]
    j=0
    for i in range(SAMPLES):
        t=lengths[-1]*i/(SAMPLES-1)
        while j<len(xy)-2 and lengths[j+1]<t:
            j+=1
        a,b=xy[j],xy[j+1]
        u=(t-lengths[j])/(lengths[j+1]-lengths[j])
        result.append((a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1])))
    return result

def angle(a,b):
    return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))

def delta(a,b):
    return abs((a-b+180)%360-180)

def metrics(a,b,w,h):
    diag=math.hypot(w,h)
    ds=[math.dist(x,y)/diag for x,y in zip(a,b)]
    # Coarse chords reduce noise from densely hand-annotated vertices.
    ix=range(0,len(a),4)
    ap=[a[i] for i in ix]; bp=[b[i] for i in ix]
    aa=[angle(x,y) for x,y in zip(ap,ap[1:])]
    bb=[angle(x,y) for x,y in zip(bp,bp[1:])]
    tang=[delta(x,y) for x,y in zip(aa,bb)]
    at=[(y-x+180)%360-180 for x,y in zip(aa,aa[1:])]
    bt=[(y-x+180)%360-180 for x,y in zip(bb,bb[1:])]
    return {"rmse":math.sqrt(sum(d*d for d in ds)/len(ds)),
            "max_deviation":max(ds),
            "tangent_deg":sum(tang)/len(tang),
            "turn_deg":sum(delta(x,y) for x,y in zip(at,bt))/len(at)}

def passes(m):
    return m["rmse"]<=MAX_RMSE and m["max_deviation"]<=.085 and m["tangent_deg"]<=MAX_TANGENT and m["turn_deg"]<=MAX_TURN

def compare(a,b,w,h):
    m=metrics(polyline(a,w,h),polyline(b,w,h),w,h)
    return dict(m,passed=passes(m))

def fit(source,target,iw,ih,w,h):
    """Find best legal cover crop with uniform zoom; no rotation/warp/flip."""
    if min(iw,ih,w,h)<=0 or w%2 or h%2:
        raise ValueError("Invalid dimensions; output must be even")
    a=polyline(source,iw,ih)
    b=polyline(target,w,h)
    base=max(w/iw,h/ih)
    best=None
    for j in range(121):
        z=1+j*.005
        # Even output pixels. Rounding creates <=2px sampling discrepancy.
        sw=2*math.ceil(iw*base*z/2); sh=2*math.ceil(ih*base*z/2)
        scaled=[(x*sw/iw,y*sh/ih) for x,y in a]
        ox=sum(x-u for (x,y),(u,v) in zip(scaled,b))/len(a)
        oy=sum(y-v for (x,y),(u,v) in zip(scaled,b))/len(a)
        ox=max(0,min(sw-w,round(ox/2)*2))
        oy=max(0,min(sh-h,round(oy/2)*2))
        out=[(x-ox,y-oy) for x,y in scaled]
        m=metrics(out,b,w,h)
        if any(not(0<=x<=w and 0<=y<=h) for x,y in out):
            continue
        rank=m["rmse"]+.0003*m["tangent_deg"]+.00015*m["turn_deg"]
        if best is None or rank<best[0]:
            best=(rank,dict(m,scale_width=sw,scale_height=sh,crop_x=ox,crop_y=oy,zoom=z,
                            projected=[[x/w,y/h] for x,y in out],passed=passes(m)))
    if best is None:
        raise ValueError("No legal crop preserves the full annotated curve")
    return best[1]

def init(root):
    p=root/"city_dna.json"
    if not p.exists():
        shutil.copyfile(film.ROOT/"templates"/"city_dna.json",p)

def read(root):
    return json.loads((root/"city_dna.json").read_text(encoding="utf-8"))

def hashfile(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def validate(root,spec,promo_data,check_assets=False):
    d=read(root)
    if d.get("schema_version")!=1 or d.get("city")!=promo_data["destination"]:
        raise ValueError("City DNA must correspond to this destination")
    need(d.get("identity"),"local shape identity")
    need(d.get("distinctiveness"),"why this contour belongs to this city; compare other cities")
    need(d.get("research"),"research evidence")
    choices=d["alternatives"]
    if len(choices)<3 or len({need(c.get("id"),"curve candidate ID") for c in choices})!=len(choices):
        raise ValueError("At least three unique city contour candidates required")
    w,h=spec["width"],spec["height"]
    selected=[c for c in choices if c.get("decision")=="selected"]
    if len(selected)!=1 or any(c.get("decision") not in ("selected","rejected") for c in choices):
        raise ValueError("Exactly one curve candidate must be selected")
    target=selected[0]["points"]
    for c in choices:
        polyline(c["points"],w,h)
        need(c.get("reason"),"curve selection comparison")
        need(c.get("origin"),"curve local origin")
    for c in choices:
        if c is not selected[0]:
            m=compare(c["points"],target,w,h)
            if m["rmse"]<.012 and m["tangent_deg"]<8:
                raise ValueError("Curve alternatives too similar; explore distinct silhouettes")
    a=d["approval"]
    if a.get("approved") is not True:
        raise ValueError("City curve requires human approval")
    need(a.get("by"),"curve approver")
    need(a.get("evidence"),"curve approval evidence")
    evidence=d["research_examples"]
    if set(x["category"] for x in evidence)!=set(CATEGORIES):
        raise ValueError("Research examples must cover nature, heritage, food and living culture")
    for x in evidence:
        need(x.get("subject"),"research subject")
        need(x.get("reference"),"research source")
        need(x.get("relationship"),"actual shape relationship")
    rows=d["shots"]
    if [s.get("id") for s in rows]!=[s["id"] for s in spec["shots"]]:
        raise ValueError("City curve shot order must match timeline")
    total=0.; covered=0.; by={c:[0.,0.] for c in CATEGORIES}
    matches=[]
    for row,t,p in zip(rows,spec["shots"],promo_data["shots"]):
        dur=t["duration"]; total+=dur
        cat=p["category"]
        if cat in by: by[cat][0]+=dur
        mode=row.get("mode")
        need(row.get("reason"),"shot curve reason "+t["id"])
        if mode=="break":
            if "curve_frame" in t:
                raise ValueError("Intentional break cannot use curve_frame")
            continue
        if mode!="follow":
            raise ValueError("Use follow or intentional break")
        need(row.get("feature"),"recognizable natural/constructed contour")
        if t["kind"]=="still":
            if t.get("curve_frame",{}).get("target")!=target or t.get("curve_frame",{}).get("source")!=row.get("source_points"):
                raise ValueError("Following still must bind source and target to timeline curve_frame")
            if check_assets:
                stream=next(s for s in film.probe(film.asset(root,t["source"]))["streams"] if s["codec_type"]=="video")
                m=fit(row["source_points"],target,stream["width"],stream["height"],w,h)
                if not m["passed"]:
                    raise ValueError("Source contour does not fit city curve: "+t["id"])
                matches.append({"id":t["id"],"fit":m})
        else:
            # Preframed video candidate: manually trace representative entry and exit.
            for k in ("entry_points","exit_points"):
                if not compare(row[k],target,w,h)["passed"]:
                    raise ValueError("Preframed video contour mismatch: "+t["id"]+" "+k)
        covered+=dur
        if cat in by: by[cat][1]+=dur
    if covered/total<MIN_COVERAGE or any(allsec<=0 or yes/allsec<.5 for allsec,yes in by.values()):
        raise ValueError("City shape must cover >=70% of runtime and >=50% of each local category")
    return {"status":"curve_plan_pass","coverage":covered/total,"category_coverage":{k:y/x for k,(x,y) in by.items()},"target":target,"fits":matches,
            "note":"Manual contour geometry only; not semantic or automatic originality validation."}

def extract(root,spec):
    d=read(root)
    out=root/"output"/"curveframes"
    out.mkdir(parents=True,exist_ok=True)
    frames={}; index=0
    for row,t in zip(d["shots"],spec["shots"]):
        count=round(t["duration"]*spec["fps"])
        if row["mode"]=="follow":
            frames[row["id"]]=sorted({index,index+(count-1)//2,index+count-1})
        index+=count
    indices=sorted({i for group in frames.values() for i in group})
    pred="+".join(f"eq(n\\,{i})" for i in indices)
    film.run(["ffmpeg","-v","error","-y","-i",root/"output"/"preview.mp4","-vf","select="+pred+",scale=960:-2","-vsync","vfr","-start_number","0","-threads","1",out/"frame_%04d.png"])
    result=[]
    for sid,ix in frames.items():
        for i in ix:
            p=out/f"frame_{indices.index(i):04d}.png"
            result.append({"shot":sid,"index":i,"file":p.relative_to(root).as_posix(),"sha256":hashfile(p)})
    return result

def final_check(root,spec,q,r):
    target=next(c["points"] for c in read(root)["alternatives"] if c["decision"]=="selected")
    frames=q.get("city_curve_frames",[])
    actual=r.get("city_curve_review",[])
    if not frames or [(a["shot"],a["index"]) for a in actual]!=[(a["shot"],a["index"]) for a in frames]:
        raise ValueError("Every actual sampled curve frame needs human trace")
    w,h=spec["width"],spec["height"]
    report=[]
    for a,b in zip(frames,actual):
        if hashfile(film.asset(root,a["file"]))!=a["sha256"]:
            raise ValueError("Curve QA frame changed")
        need(b.get("evidence"),"actual contour evidence")
        m=compare(b["points"],target,w,h)
        if not m["passed"]:
            raise ValueError("Final rendered city contour mismatch: "+a["shot"]+" frame "+str(a["index"]))
        report.append(dict(shot=a["shot"],index=a["index"],**m))
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("fit")
    a.add_argument("source",type=Path,help="JSON list of normalized source points")
    a.add_argument("target",type=Path,help="JSON list of normalized target points")
    a.add_argument("--source-size",nargs=2,type=int,required=True)
    a.add_argument("--output-size",nargs=2,type=int,required=True)
    a=s.add_parser("check")
    a.add_argument("project",type=Path)
    args=p.parse_args()
    try:
        if args.cmd=="fit":
            m=fit(json.loads(args.source.read_text(encoding="utf-8")),json.loads(args.target.read_text(encoding="utf-8")),*args.source_size,*args.output_size)
            film.save(m)
        else:
            import promo
            film.save(validate(args.project,film.load(args.project),promo.read(args.project),True))
    except (ValueError,OSError,KeyError,TypeError,AttributeError,StopIteration) as e:
        p.exit(1,f"Error: {e}\n")

if __name__=="__main__":
    main()
