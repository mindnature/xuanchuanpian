"""Declared provenance and original-production gate, not legal certification."""
import json
import shutil
import film

ORIGINAL={"own_capture","independent_ai","own_procedural","own_3d","own_composite"}
KINDS=ORIGINAL|{"licensed_stock","public_domain","licensed_derivative"}
VISUAL_MODES={"documentary","artistic_reconstruction","stylized_transition"}

def need(v,label):
    if not isinstance(v,str) or not v.strip() or v.strip().lower() in ("pending","todo","tbd","unknown","待定","待填写"):
        raise ValueError("Missing rights evidence: "+label)
    return v.strip()

def init(root):
    p=root/"rights.json"
    if not p.exists():
        shutil.copyfile(film.ROOT/"templates"/"rights.json",p)

def read(root):
    return json.loads((root/"rights.json").read_text(encoding="utf-8"))

def validate(root,spec,check_assets=False):
    import finish
    r=read(root)
    if r.get("schema_version")!=1:
        raise ValueError("Invalid rights schema")
    usage=need(r.get("intended_use"),"intended usage")
    need(r.get("disclosure"),"AI/creative reconstruction disclosure plan or no-AI rationale")
    need(r.get("font_rights"),"font usage rights")
    rows=r["assets"]
    paths={}
    for row in rows:
        path=row["file"]
        canonical=film.asset(root,path,check_assets)
        if canonical in paths:
            raise ValueError("Duplicate rights entry: "+path)
        paths[canonical]=row
        kind=row.get("kind")
        if kind not in KINDS:
            raise ValueError("Unapproved or reference-only asset: "+path)
        for k in ("source","permission","evidence","attribution"):
            need(row.get(k),path+" "+k)
        if row.get("cleared") is not True:
            raise ValueError("Rights not cleared: "+path)
        if kind=="independent_ai":
            for k in ("tool","prompt","inputs_and_terms"):
                need(row.get(k),path+" "+k)
        if kind=="licensed_derivative":
            need(row.get("derivative_permission"),path+" derivative permission")
    for name in finish.asset_names(spec):
        if film.asset(root,name,check_assets) not in paths:
            raise ValueError("Missing rights entry: "+name)
    # Own composite is not a shortcut around licensed constituent assets.
    for row in rows:
        kind=row["kind"]
        deps=row.get("dependencies",[])
        if kind in ("own_composite","licensed_derivative") and not deps:
            raise ValueError("Composite/derivative requires constituent assets")
        if kind=="independent_ai" and row.get("uses_reference_pixels") is not False and not deps:
            raise ValueError("AI must declare reference-pixel dependencies or explicit independent generation")
        for name in deps:
            if film.asset(root,name,check_assets) not in paths:
                raise ValueError("Uncleared constituent: "+name)
    visiting=set(); memo={}
    def original(path):
        if path in memo:
            return memo[path]
        if path in visiting:
            raise ValueError("Circular rights dependency")
        visiting.add(path)
        row=paths[path]
        parents=[original(film.asset(root,x,check_assets)) for x in row.get("dependencies",[])]
        value=row["kind"] in ORIGINAL and all(parents)
        visiting.remove(path)
        memo[path]=value
        return value
    for path in paths:
        original(path)
    creative=0.
    total=sum(s["duration"] for s in spec["shots"])
    for s in spec["shots"]:
        path=film.asset(root,s["source"],check_assets)
        row=paths[path]
        if s.get("enhancement"):
            source=film.asset(root,s["enhancement"]["original_source"],check_assets)
            if source not in [film.asset(root,n,check_assets) for n in row.get("dependencies",[])]:
                raise ValueError("Enhanced asset must disclose original dependency: "+s["id"])
        if original(path):
            creative+=s["duration"]
        m=s.get("reality_mode")
        if m not in VISUAL_MODES:
            raise ValueError("Declare shot reality_mode: "+s["id"])
        if m!="documentary":
            need(s.get("artistic_changes"),"artistic changes "+s["id"])
            need(s.get("local_invariants"),"local cultural/factual invariants "+s["id"])
        elif row["kind"]=="independent_ai":
            raise ValueError("Generated shot cannot be called documentary footage")
    if creative/total<.7:
        raise ValueError("Original-led tourism requires >=70% independently produced runtime")
    return {"status":"declared_rights_gate_pass","original_runtime_share":creative/total,"assets":len(rows),"intended_use":usage,
            "note":"Declared provenance, not legal determination. Verify rights, terms, input permissions and disclosure manually."}
