"""Conservative photographic finishing, captions and local audio stems.

No generative model calls. AI-retouched assets can be imported with provenance.
"""
import math
import unicodedata

GRADE = {"contrast":(.85,1.20,1.),"brightness":(-.08,.08,0.),
         "saturation":(.65,1.25,1.),"gamma":(.85,1.18,1.),
         "warmth":(-.08,.08,0.),"denoise":(0,2,0),"sharpen":(0,.6,0)}
MOTION = {"start_zoom":(1,1.25,1),"end_zoom":(1,1.25,1),
          "anchor_x":(0,1,.5),"anchor_y":(0,1,.5)}
FINISH_DESIGN = ("protected_features","visual_enhancement","before_after_plan",
                 "caption_design","sound_strategy")
FINISH_REVIEW = ("photographic_realism","protected_features","before_after",
                 "caption_readability","sound_and_narration")

def bounded(v, label, low, high):
    if isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not low<=v<=high:
        raise ValueError(f"{label} must be a finite number in [{low}, {high}]")
    return float(v)

def values(data, rules, label):
    if not isinstance(data,dict) or set(data)-set(rules):
        raise ValueError(f"Invalid {label} fields")
    return {k:bounded(data.get(k,default),label+"."+k,lo,hi)
            for k,(lo,hi,default) in rules.items()}

def text(v,label):
    if not isinstance(v,str) or not v.strip() or v.strip().lower() in ("pending","todo","tbd","待填写","待定","未审核"):
        raise ValueError("Missing "+label)
    return v.strip()

def asset_names(spec):
    names={s["source"] for s in spec["shots"]}
    if spec.get("audio"):
        names.add(spec["audio"]["source"])
    names.update(t["source"] for t in spec.get("audio_tracks",[]))
    for s in spec["shots"]:
        if s.get("enhancement"):
            names.add(s["enhancement"]["original_source"])
    return names

def has_audio(spec):
    return bool(spec.get("audio") or spec.get("audio_tracks"))

def caption_settings(spec):
    st=spec.get("caption_style",{})
    if not isinstance(st,dict) or set(st)-{"font","size_ratio","bottom_margin_ratio"}:
        raise ValueError("Invalid caption style")
    font=st.get("font","Noto Sans CJK SC")
    if not isinstance(font,str) or not font.strip() or len(font)>100 or any(c in font for c in ",{}\\\r\n"):
        raise ValueError("Invalid caption font")
    size=max(12,round(min(spec["width"],spec["height"])*bounded(st.get("size_ratio",.045),"font size",.025,.07)))
    margin=round(spec["height"]*bounded(st.get("bottom_margin_ratio",.08),"caption margin",.04,.18))
    return font,size,margin

def display_units(s):
    return sum(1 if unicodedata.east_asian_width(c) in ("W","F","A") else .55 for c in s)

def validate(root,spec,check_assets,asset,probe):
    target=spec["target_duration"]
    for s in spec["shots"]:
        if "grade" in s:
            values(s["grade"],GRADE,"grade")
        if "motion" in s:
            values(s["motion"],MOTION,"motion")
            if s["kind"]!="still" or s.get("fit","contain")!="cover":
                raise ValueError("Controlled zoom is only supported for stills with fit=cover")
        if "curve_frame" in s:
            from citycurve import polyline, fit
            if s["kind"]!="still" or s.get("fit")!="cover" or "motion" in s or "frame_anchor" in s:
                raise ValueError("curve_frame needs cover still without motion or other anchor")
            c=s["curve_frame"]
            if not isinstance(c,dict) or set(c)!={"source","target"}:
                raise ValueError("curve_frame requires source and target point lists")
            polyline(c["source"],spec["width"],spec["height"])
            polyline(c["target"],spec["width"],spec["height"])
            if check_assets:
                stream=next(x for x in probe(asset(root,s["source"]))["streams"] if x["codec_type"]=="video")
                if not fit(c["source"],c["target"],stream["width"],stream["height"],spec["width"],spec["height"])["passed"]:
                    raise ValueError("Curve framing mismatch: "+s["id"])
        if "frame_anchor" in s:
            if s["kind"]!="still" or s.get("fit")!="cover" or "motion" in s:
                raise ValueError("frame_anchor requires cover still without motion")
            a=s["frame_anchor"]
            if not isinstance(a,dict) or set(a)!={"source","target","zoom"}:
                raise ValueError("Invalid frame_anchor")
            for key in ("source","target"):
                if not isinstance(a[key],list) or len(a[key])!=2:
                    raise ValueError("Invalid frame_anchor point")
                for v in a[key]:
                    bounded(v,key,0,1)
            bounded(a["zoom"],"anchor zoom",1,1.6)
            if check_assets:
                stream=next(x for x in probe(asset(root,s["source"]))["streams"] if x["codec_type"]=="video")
                anchor_crop(s,spec["width"],spec["height"],stream["width"],stream["height"])
        if "enhancement" in s:
            e=s["enhancement"]
            if not isinstance(e,dict) or e.get("method") not in ("ai_retouch","ai_restoration","manual_composite"):
                raise ValueError("Invalid external enhancement method")
            original=asset(root,e.get("original_source"),check_assets)
            if original==asset(root,s["source"],check_assets):
                raise ValueError("Retouched asset must retain distinct original")
            for k in ("protected_features","notes","tool"):
                text(e.get(k),"enhancement."+k)
    mode=spec.get("narration_mode")
    if mode is not None and mode not in ("none","voiceover"):
        raise ValueError("narration_mode must be none or voiceover")
    captions=spec.get("captions",[])
    if not isinstance(captions,list):
        raise ValueError("captions must be a list")
    caption_mode=spec.get("caption_mode","subtitles" if mode is not None else None)
    if caption_mode not in (None,"subtitles","none"):
        raise ValueError("Invalid caption_mode")
    if caption_mode=="subtitles" and not captions:
        raise ValueError("Subtitle mode requires timed captions")
    if caption_mode=="none" and captions:
        raise ValueError("caption_mode=none conflicts with captions")
    if captions or "caption_style" in spec:
        _,size,_=caption_settings(spec)
        capacity=.84*spec["width"]/size
        end=0
        for cue in captions:
            a=bounded(cue.get("start"),"caption start",0,target)
            b=bounded(cue.get("end"),"caption end",0,target)
            if b-a<.8-1e-6 or a<end-1e-6:
                raise ValueError("Caption cues must be sorted, nonoverlapping, at least 0.8s")
            content=text(cue.get("text"),"caption")
            if any(c in content for c in "{}\\\r") or any(ord(c)<32 and c!="\n" for c in content):
                raise ValueError("Caption contains unsupported ASS markup/control characters")
            lines=content.split("\n")
            if len(lines)>2 or any(not line.strip() or display_units(line)>capacity for line in lines):
                raise ValueError("Caption exceeds two lines or safe width; rewrite/split it")
            if sum(display_units(line) for line in lines)/(b-a)>12:
                raise ValueError("Caption too fast; shorten text or extend duration")
            end=b
    tracks=spec.get("audio_tracks",[])
    if not isinstance(tracks,list) or len(tracks)>24:
        raise ValueError("audio_tracks must be a list of up to 24 stems")
    if spec.get("audio") and (tracks or mode is not None):
        raise ValueError("Use declared audio_tracks for V2.1; do not combine with legacy audio")
    ids=set()
    voices=0
    for t in tracks:
        tid=text(t.get("id"),"track id")
        if tid in ids:
            raise ValueError("Duplicate audio track id")
        ids.add(tid)
        role=t.get("role")
        if role not in ("music","ambience","effects","voice"):
            raise ValueError("Invalid audio role")
        if role=="voice":
            voices+=1
        src=asset(root,t.get("source"),check_assets)
        start=bounded(t.get("start",0),"track start",0,target)
        offset=bounded(t.get("in",0),"track in",0,86400)
        duration=bounded(t.get("duration"),"track duration",.01,target)
        if start+duration>target+1e-6:
            raise ValueError("Audio track exceeds project duration")
        bounded(t.get("gain_db",0),"gain_db",-60,6)
        fi=bounded(t.get("fade_in",0),"fade_in",0,duration)
        fo=bounded(t.get("fade_out",0),"fade_out",0,duration)
        if fi+fo>duration+1e-6:
            raise ValueError("Audio fades exceed duration")
        if check_assets:
            m=probe(src)
            st=next((x for x in m["streams"] if x["codec_type"]=="audio"),None)
            if st is None:
                raise ValueError("Audio stem contains no audio stream")
            length=st.get("duration") or m["format"].get("duration")
            if length not in (None,"N/A") and offset+duration>float(length)+.025:
                raise ValueError("Audio stem shorter than selected range")
    if voices and mode!="voiceover":
        raise ValueError("Voice is opt-in: set narration_mode=voiceover explicitly")
    if mode=="voiceover" and not voices:
        raise ValueError("Voiceover mode requires a declared voice stem")

def grade_filters(shot):
    g=values(shot.get("grade",{}),GRADE,"grade")
    f=[]
    if g["denoise"]:
        n=g["denoise"]
        f.append(f"hqdn3d={n}:{n*.75}:{n*1.5}:{n}")
    if any(g[k]!=GRADE[k][2] for k in ("contrast","brightness","saturation","gamma")):
        f.append("eq="+":".join(f"{k}={g[k]}" for k in ("contrast","brightness","saturation","gamma")))
    if g["warmth"]:
        n=g["warmth"]
        f.append(f"colorbalance=rs={n}:bs={-n}:rm={n/2}:bm={-n/2}:pl=1")
    return f

def anchor_crop(shot,w,h,iw,ih):
    """Compute geometry-preserving framing of an annotated real source point."""
    a=shot["frame_anchor"]
    if not isinstance(a,dict) or set(a)!={"source","target","zoom"}:
        raise ValueError("frame_anchor requires source, target, zoom")
    pts=[]
    for key in ("source","target"):
        p=a[key]
        if not isinstance(p,list) or len(p)!=2:
            raise ValueError("frame_anchor points must be [x,y]")
        pts.append([bounded(v,key,0,1) for v in p])
    z=bounded(a["zoom"],"anchor zoom",1,1.6)
    if not iw or not ih:
        raise ValueError("Source dimensions unavailable")
    scale=max(w/iw,h/ih)*z
    sw=2*math.ceil(iw*scale/2)
    sh=2*math.ceil(ih*scale/2)
    sx,sy=pts[0]
    tx,ty=pts[1]
    x=sx*sw-tx*w
    y=sy*sh-ty*h
    if x < -1 or y < -1 or x > sw-w+1 or y > sh-h+1:
        raise ValueError("Anchor framing infeasible without empty borders; select another composition or zoom")
    x=max(0,min(sw-w,round(x/2)*2))
    y=max(0,min(sh-h,round(y/2)*2))
    return {"scale_width":sw,"scale_height":sh,"crop_x":x,"crop_y":y,
            "actual_anchor":[(sx*sw-x)/w,(sy*sh-y)/h]}

def video_filter(shot,w,h,fps,source_size=None):
    motion=shot.get("motion")
    sw,sh=(w*2,h*2) if motion is not None else (w,h)
    mode=shot.get("fit","contain")
    f=grade_filters(shot)
    if "curve_frame" in shot:
        from citycurve import fit
        c=shot["curve_frame"]
        a=fit(c["source"],c["target"],*source_size,w,h)
        if not a["passed"]:
            raise ValueError("Curve framing mismatch")
        f.append(f"scale={a['scale_width']}:{a['scale_height']}:flags=lanczos")
        f.append(f"crop={w}:{h}:{a['crop_x']}:{a['crop_y']}")
    elif "frame_anchor" in shot:
        a=anchor_crop(shot,w,h,*source_size)
        f.append(f"scale={a['scale_width']}:{a['scale_height']}:flags=lanczos")
        f.append(f"crop={w}:{h}:{a['crop_x']}:{a['crop_y']}")
    else:
        f.append(f"scale={sw}:{sh}:force_original_aspect_ratio="+("decrease" if mode=="contain" else "increase")+":flags=lanczos")
        f.append(f"pad={sw}:{sh}:(ow-iw)/2:(oh-ih)/2" if mode=="contain" else f"crop={sw}:{sh}")
    if motion is not None:
        m=values(motion,MOTION,"motion")
        n=max(1,round(shot["duration"]*fps)-1)
        p=f"min(on/{n},1)"
        smooth=f"({p})*({p})*(3-2*({p}))"
        z=f"{m['start_zoom']}+({m['end_zoom']-m['start_zoom']})*({smooth})"
        f.append(f"zoompan=z='{z}':x='(iw-iw/zoom)*{m['anchor_x']}':y='(ih-ih/zoom)*{m['anchor_y']}':d=1:s={w}x{h}:fps={fps}")
    sharpen=values(shot.get("grade",{}),GRADE,"grade")["sharpen"]
    if sharpen:
        f.append(f"unsharp=5:5:{sharpen}:5:5:0")
    f.extend(["setsar=1",f"fps={fps}","format=yuv420p"])
    return ",".join(f)

def timestamp(t):
    cs=round(t*100)
    h,rem=divmod(cs,360000)
    m,rem=divmod(rem,6000)
    s,cs=divmod(rem,100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

def write_ass(spec,path):
    font,size,margin=caption_settings(spec)
    horizontal=round(spec["width"]*.08)
    outline=max(1,round(size*.055))
    content=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {spec['width']}
PlayResY: {spec['height']}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{font},{size},&H00F4F4F4,&H00F4F4F4,&H00202020,&H00000000,0,0,0,0,100,100,0,0,1,{outline},0,2,{horizontal},{horizontal},{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for cue in spec["captions"]:
        t=cue["text"].replace("\n",r"\N")
        content+=f"Dialogue: 0,{timestamp(cue['start'])},{timestamp(cue['end'])},Caption,,0,0,0,,{t}\n"
    path.write_text(content,encoding="utf-8-sig")

def audio_arguments(spec,root,asset):
    """Input args and filter graph/output mapping for explicitly declared stems."""
    tracks=spec.get("audio_tracks",[])
    if not tracks:
        return [],[]
    args=[]
    filters=[]
    target=spec["target_duration"]
    for i,t in enumerate(tracks,1):
        args+=["-i",asset(root,t["source"])]
        d=t["duration"]
        start=t.get("start",0)
        chain=f"[{i}:a:0]atrim=start={t.get('in',0)}:duration={d},asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={t.get('gain_db',0)}dB"
        if t.get("fade_in",0):
            chain+=f",afade=t=in:st=0:d={t['fade_in']}"
        if t.get("fade_out",0):
            chain+=f",afade=t=out:st={d-t['fade_out']}:d={t['fade_out']}"
        chain+=f",adelay={round(start*1000)}:all=1,apad,atrim=duration={target}[a{i}]"
        filters.append(chain)
    labels="".join(f"[a{i}]" for i in range(1,len(tracks)+1))
    filters.append(f"{labels}amix=inputs={len(tracks)}:duration=longest:normalize=0,alimiter=limit=0.891:level=false:latency=true,atrim=duration={target}[mix]")
    return args,["-filter_complex",";".join(filters),"-map","0:v:0","-map","[mix]","-c:a","aac","-b:a","192k","-t",str(target)]
