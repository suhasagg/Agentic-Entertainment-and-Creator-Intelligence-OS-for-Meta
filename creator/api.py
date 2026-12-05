import os, json, hmac, secrets, subprocess, logging, time
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from .models import *
from .store import *
from .runtime import generate
from .render import render
from . import meta, memory, jobs
from .checkpoints import approval as checkpoint_approval
from .execution import RenderAgent,DistributionAgent,GovernanceAgent,CreatorIntelligenceAgent

app=FastAPI(title="Agentic Entertainment & Creator Intelligence OS",version="0.1.0")
log=logging.getLogger("creator")
WEB=Path(__file__).resolve().parent.parent/"web"
Image.MAX_IMAGE_PIXELS=20_000_000

def keys():
    value=json.loads(os.getenv("CREATOR_KEYS","{}"))
    if not isinstance(value,dict) or any(not isinstance(k,str) or not isinstance(v,str) or len(v)<24 for k,v in value.items()):
        raise RuntimeError("CREATOR_KEYS must map users to random tokens of >=24 characters")
    if len(set(value.values()))!=len(value): raise RuntimeError("Duplicate tokens")
    return value

def auth(authorization: Annotated[str|None,Header()]=None):
    token=authorization[7:] if authorization and authorization.startswith("Bearer ") else ""
    for user,key in keys().items():
        if hmac.compare_digest(token.encode(),key.encode()): return user
    raise HTTPException(401,"Bearer token required")
User=Annotated[str,Depends(auth)]

@app.get("/health")
def health(): return {"status":"ok","live_publish":os.getenv("META_LIVE_PUBLISH")=="1"}
@app.get("/")
def home(): return FileResponse(WEB/"index.html")
app.mount("/static",StaticFiles(directory=WEB),name="static")

@app.post("/api/assets",status_code=201)
def asset(user:User,file:UploadFile=File(...)):
    from io import BytesIO
    raw=file.file.read(10_000_001)
    if len(raw)>10_000_000: raise HTTPException(413,"Image exceeds 10 MB")
    aid=uid();path=ROOT/"assets"/(aid+".jpg")
    try:
        with Image.open(BytesIO(raw)) as im:
            if im.format not in ("JPEG","PNG","WEBP") or im.width*im.height>20_000_000: raise ValueError("Unsupported image")
            clean=ImageOps.exif_transpose(im).convert("RGB");clean.thumbnail((1920,1920));clean.save(path,"JPEG",quality=90)
    except (OSError,ValueError,Image.DecompressionBombError):
        path.unlink(missing_ok=True);raise HTTPException(422,"Invalid image")
    with db(True) as c: c.execute("INSERT INTO assets VALUES(?,?,?)",(aid,user,path.name))
    return {"id":aid}

def check_assets(c,b,user):
    for aid in b.asset_ids:
        if not c.execute("SELECT 1 FROM assets WHERE id=? AND owner=?",(aid,user)).fetchone(): raise HTTPException(404,"Asset not found")
def rights(b):
    if not GovernanceAgent().check(b):
        raise HTTPException(409,"Rights, original/licensed media and likeness consent required")
def run(b,memory=""):
    try: return generate(b,memory)
    except ValueError as e: raise HTTPException(422,str(e))

@app.post("/api/projects",status_code=201)
def create(b:Brief,user:User):
    rights(b)
    with db() as c: check_assets(c,b,user)
    result=run(b);p=uid()
    with db(True) as c:
        c.execute("INSERT INTO projects VALUES(?,?,?,?,1,0,NULL,?)",(p,user,dump(b.model_dump(mode="json")),dump(result),now()))
        memory.record(c,p,1,b.model_dump(mode="json"),result)
        audit(c,p,user,"created",{"provider":result["provider"]})
        return view(project(c,p,user))

@app.get("/api/projects")
def listing(user:User):
    with db() as c:
        return [view(q) for q in c.execute("SELECT * FROM projects WHERE owner=? OR id IN (SELECT project FROM members WHERE user=?) ORDER BY updated DESC",(user,user))]
@app.get("/api/projects/{p}")
def get(p:str,user:User):
    with db() as c: return view(project(c,p,user))

@app.post("/api/projects/{p}/revise")
def revise(p:str,b:Brief,user:User):
    rights(b)
    with db() as c:
        old=project(c,p,user,True);check_assets(c,b,user)
        rev=old["revision"]; prior=memory.context(c,p) or load(old["result"])["plan"]["world_bible"]
    if prior=="{}": prior=load(old["result"])["plan"]["world_bible"]
    result=run(b,prior)
    with db(True) as c:
        old=project(c,p,user,True)
        if old["revision"]!=rev: raise HTTPException(409,"Revision changed")
        if c.execute("SELECT 1 FROM publish WHERE project=? AND state NOT IN ('published','manual_reconciliation')",(p,)).fetchone(): raise HTTPException(409,"Publishing in progress")
        c.execute("UPDATE projects SET brief=?,result=?,revision=revision+1,approved=0,render=NULL,updated=? WHERE id=?",(dump(b.model_dump(mode="json")),dump(result),now(),p))
        c.execute("DELETE FROM exports WHERE project=?",(p,))
        c.execute("DELETE FROM playback WHERE project=?",(p,))
        memory.record(c,p,rev+1,b.model_dump(mode="json"),result)
        audit(c,p,user,"revised",{"from":rev})
        return view(project(c,p,user))

@app.post("/api/projects/{p}/invite")
def invite(p:str,b:Invite,user:User):
    if b.user not in keys(): raise HTTPException(404,"User not found")
    with db(True) as c:
        project(c,p,user,True);c.execute("INSERT OR IGNORE INTO members VALUES(?,?)",(p,b.user));audit(c,p,user,"member_added",{"user":b.user})
    return {"ok":True}
@app.get("/api/projects/{p}/social")
def social(p:str,user:User):
    with db() as c:
        q=project(c,p,user)
        play=c.execute("SELECT * FROM playback WHERE project=?",(p,)).fetchone()
        return {"comments":[dict(r) for r in c.execute("SELECT user,text,ts FROM comments WHERE project=? ORDER BY ts DESC LIMIT 100",(p,))],
            "votes":[dict(r) for r in c.execute("SELECT option,count(*) AS count FROM votes WHERE project=? AND revision=? GROUP BY option",(p,q["revision"]))],
            "playback":dict(play) if play else None,"server_time":now()}
@app.post("/api/projects/{p}/comments")
def comment(p:str,b:Comment,user:User):
    with db(True) as c: project(c,p,user);c.execute("INSERT INTO comments VALUES(?,?,?,?,?)",(uid(),p,user,b.text,now()))
    return {"ok":True}
@app.post("/api/projects/{p}/vote")
def vote(p:str,b:Vote,user:User):
    with db(True) as c:
        q=project(c,p,user)
        if b.option>=len(load(q["result"])["plan"]["alternatives"]): raise HTTPException(422,"Option unavailable")
        c.execute("INSERT INTO votes VALUES(?,?,?,?) ON CONFLICT(project,user,revision) DO UPDATE SET option=excluded.option",(p,user,q["revision"],b.option))
    return {"ok":True}
@app.post("/api/projects/{p}/playback")
def playback(p:str,b:Playback,user:User):
    with db(True) as c:
        project(c,p,user,True)
        c.execute("INSERT INTO playback VALUES(?,?,?,?) ON CONFLICT(project) DO UPDATE SET position=excluded.position,playing=excluded.playing,ts=excluded.ts",(p,b.position,int(b.playing),now()))
    return {"ok":True}

@app.post("/api/projects/{p}/render")
def render_project(p:str,user:User,expected_revision:int|None=None,use_generated:bool=False):
    with db() as c:
        q=project(c,p,user,True);b=Brief.model_validate_json(q["brief"]);rights(b)
        rev=q["revision"];plan=load(q["result"])["plan"]
        if expected_revision is not None and rev!=expected_revision: raise HTTPException(409,"Revision changed")
        paths=[ROOT/"assets"/c.execute("SELECT path FROM assets WHERE id=? AND owner=?",(a,user)).fetchone()["path"] for a in b.asset_ids]
        if q["render"]:
            if use_generated: raise HTTPException(409,"This revision already has a render; revise before generating a new assembly")
            return view(q)
        generated={}
        if use_generated:
            jobs.init(c)
            for row in c.execute("SELECT kind,scene,artifact FROM creator_jobs WHERE project=? AND revision=? AND state='succeeded' AND artifact IS NOT NULL ORDER BY CASE WHEN kind='muse_image' THEN 1 ELSE 0 END",(p,rev)):
                kind="image" if row["kind"]=="muse_image" else row["kind"]
                generated.setdefault(row["scene"],{})[kind]=ROOT/"generated"/row["artifact"]
    try:
        if use_generated:
            if not generated: raise HTTPException(409,"No generated artifacts available for this revision")
            filename=RenderAgent().run(plan,b.experience.value,paths,generated)
        else: filename=RenderAgent().run(plan,b.experience.value,paths)
    except (OSError,subprocess.SubprocessError): raise HTTPException(503,"Local FFmpeg render failed")
    with db(True) as c:
        q=project(c,p,user,True)
        if q["revision"]!=rev or q["render"]:
            (ROOT/"renders"/filename).unlink(missing_ok=True)
            if q["revision"]!=rev: raise HTTPException(409,"Revision changed")
            if use_generated: raise HTTPException(409,"Another render won the revision race")
            return view(q)
        c.execute("UPDATE projects SET render=?,approved=0 WHERE id=?",(filename,p))
        audit(c,p,user,"rendered",{"revision":rev});return view(project(c,p,user))

@app.get("/api/projects/{p}/video")
def video(p:str,user:User):
    with db() as c:
        q=project(c,p,user)
        if not q["render"]: raise HTTPException(404,"Render not ready")
        return FileResponse(ROOT/"renders"/q["render"],media_type="video/mp4")

@app.post("/api/projects/{p}/approve")
def approve(p:str,b:Approval,user:User):
    with db(True) as c:
        q=project(c,p,user,True);rights(Brief.model_validate_json(q["brief"]))
        if q["revision"]!=b.revision or not q["render"] or not b.confirm_rights or not b.confirm_distribution:
            raise HTTPException(409,"Review current rendered revision and confirm rights and distribution")
        try:
            decision=checkpoint_approval(p,b.revision,q["render"],{"confirm_rights":b.confirm_rights,"confirm_distribution":b.confirm_distribution})
        except Exception:
            log.exception("Approval checkpoint unavailable")
            raise HTTPException(503,"Approval checkpoint unavailable")
        if not decision["approved"]: raise HTTPException(409,"Approval checkpoint rejected")
        c.execute("UPDATE projects SET approved=revision WHERE id=?",(p,))
        audit(c,p,user,"approved",{"revision":b.revision})
        return view(project(c,p,user))

def meta_release_manifest(p,revision,platform,account,user,caption):
    from compliance import digest
    return {"id":"meta-"+p+"-"+str(revision)+"-"+platform,
            "release_hash":digest({"project":p,"revision":revision,"platform":platform,"channel":account,"creator":user,"caption":caption}),
            "platform":platform,"channel":account,"creator":user}

@app.get("/api/projects/{p}/compliance-manifest/{platform}")
def compliance_manifest(p:str,platform:str,user:User):
    if platform not in {"instagram","facebook"} or user!=os.getenv("META_PUBLISHER"):raise HTTPException(403,"Configured publisher required")
    try: account,_,_=meta.config(platform)
    except meta.MetaError as e:raise HTTPException(409,str(e))
    with db() as c:
        q=project(c,p,user,True)
        if q["approved"]!=q["revision"] or not q["render"]:raise HTTPException(409,"Current approved render required")
        caption=load(q["result"])["plan"]["caption"]+" | AI-assisted creative production"
        return meta_release_manifest(p,q["revision"],platform,account,user,caption)

@app.post("/api/projects/{p}/publish")
def publish(p:str,b:Publish,user:User):
    if not b.confirm or user!=os.getenv("META_PUBLISHER"): raise HTTPException(403,"Configured publisher confirmation required")
    try: account,_,_=meta.config(b.platform)
    except meta.MetaError as e: raise HTTPException(409,str(e))
    base=os.getenv("PUBLIC_BASE_URL","").rstrip("/")
    parsed=urlsplit(base)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment: raise HTTPException(409,"Configure public HTTPS media origin")
    with db(True) as c:
        q=project(c,p,user,True)
        if q["revision"]!=b.revision or q["approved"]!=b.revision or not q["render"]: raise HTTPException(409,"Current rendered revision must be approved")
        old=c.execute("SELECT state,external FROM publish WHERE project=? AND revision=? AND platform=?",(p,b.revision,b.platform)).fetchone()
        if old: return dict(old)
        caption=load(q["result"])["plan"]["caption"]+" | AI-assisted creative production"
        manifest=meta_release_manifest(p,b.revision,b.platform,account,user,caption)
        from compliance import require_commercial_gate
        try:
            clearance=require_commercial_gate(manifest["id"],ROOT/"renders"/q["render"],manifest["release_hash"],b.platform,account,user)
            if clearance["synthetic"] or clearance["paid_promotion"]:raise ValueError("Use manual native disclosure and approved publishing tools")
        except (ValueError,OSError,KeyError,TypeError) as e:raise HTTPException(409,"Compliance release held: "+str(e))
        token=secrets.token_urlsafe(32)
        c.execute("INSERT INTO exports VALUES(?,?,?,?)",(token,p,b.revision,now()+3600))
        c.execute("INSERT INTO publish VALUES(?,?,?,?,NULL,NULL)",(p,b.revision,b.platform,"started"))
        caption=load(q["result"])["plan"]["caption"]+" | AI-assisted creative production"
        audit(c,p,user,"publish_started",{"platform":b.platform,"revision":b.revision})
    def record(state,external):
        with db(True) as c: c.execute("UPDATE publish SET state=?,external=? WHERE project=? AND revision=? AND platform=?",(state,external,p,b.revision,b.platform))
    try:
        external=DistributionAgent().run(b.platform,base+"/export/"+token,caption,record)
        record("published",external);return {"state":"published","external":external}
    except Exception:
        log.warning("Publish requires reconciliation for project %s",p)
        with db(True) as c:
            c.execute("UPDATE publish SET state='manual_reconciliation',error='Check Meta before retrying' WHERE project=? AND revision=? AND platform=?",(p,b.revision,b.platform))
            audit(c,p,user,"publish_uncertain",{"platform":b.platform})
        raise HTTPException(502,"Publishing outcome uncertain; reconcile in Meta, do not retry")

@app.get("/export/{token}")
def exported(token:str):
    with db() as c:
        q=c.execute("SELECT p.render FROM exports e JOIN projects p ON p.id=e.project WHERE e.token=? AND e.expires>? AND p.revision=e.revision AND p.approved=e.revision",(token,now())).fetchone()
        if not q or not q["render"]: raise HTTPException(404,"Export unavailable")
        return FileResponse(ROOT/"renders"/q["render"],media_type="video/mp4",headers={"Cache-Control":"private, no-store"})

@app.get("/api/projects/{p}/publishing")
def publishing(p:str,user:User):
    with db() as c:
        project(c,p,user,True)
        return [dict(r) for r in c.execute("SELECT revision,platform,state,external,error FROM publish WHERE project=?",(p,))]
@app.post("/api/projects/{p}/metrics")
def metrics(p:str,b:Metrics,user:User):
    with db(True) as c:
        project(c,p,user,True);c.execute("INSERT INTO metrics VALUES(?,?,?)",(p,now(),dump(b.model_dump())))
    return {"ok":True}
@app.get("/api/projects/{p}/intelligence")
def intelligence(p:str,user:User):
    with db() as c:
        project(c,p,user)
        q=c.execute("SELECT values_json,ts FROM metrics WHERE project=? ORDER BY ts DESC LIMIT 1",(p,)).fetchone()
        if not q:return {"source":"manual","recommendations":["Add creator metrics to enable feedback."]}
        return CreatorIntelligenceAgent().analyze(load(q["values_json"]))
@app.get("/api/projects/{p}/audit")
def history(p:str,user:User):
    with db() as c:
        project(c,p,user,True)
        return [dict(r) for r in c.execute("SELECT actor,event,details,ts FROM audit WHERE project=? ORDER BY id DESC",(p,))]

@app.get("/api/projects/{p}/memory")
def memory_layers(p:str,user:User):
    with db() as c:
        project(c,p,user,True)
        return memory.read(c,p)

@app.post("/api/projects/{p}/review")
def prepare_review(p:str,user:User):
    with db(True) as c:
        q=project(c,p,user,True)
        if not q["render"]: raise HTTPException(409,"Render not ready")
        try: return checkpoint_approval(p,q["revision"],q["render"])
        except Exception: raise HTTPException(503,"Checkpoint unavailable")

@app.post("/api/projects/{p}/jobs",status_code=202)
def submit_job(p:str,b:JobRequest,user:User):
    if not b.confirm: raise HTTPException(409,"Confirm job and possible provider spend")
    return jobs.submit(p,user,b.kind,b.scene,b.revision)

@app.get("/api/projects/{p}/jobs")
def list_jobs(p:str,user:User):
    with db() as c:
        project(c,p,user,True);jobs.init(c)
        return [jobs.public(r) for r in c.execute("SELECT * FROM creator_jobs WHERE project=? ORDER BY updated DESC",(p,))]

@app.get("/api/projects/{p}/jobs/{j}/artifact")
def job_artifact(p:str,j:str,user:User):
    with db() as c:
        q=project(c,p,user,True);jobs.init(c)
        row=c.execute("SELECT * FROM creator_jobs WHERE project=? AND id=? AND revision=? AND state='succeeded'",(p,j,q["revision"])).fetchone()
        if not row or not row["artifact"]: raise HTTPException(404,"Artifact unavailable")
        kind=row["kind"];types={"muse_image":"image/png","image":"image/png","video":"video/mp4","voice":"audio/mpeg","music":"audio/mpeg"}
        return FileResponse(ROOT/"generated"/row["artifact"],media_type=types[kind])

@app.get("/api/projects/{p}/live-insights/{platform}")
def live_insights(p:str,platform:str,user:User):
    if platform not in ("facebook","instagram") or user!=os.getenv("META_PUBLISHER"): raise HTTPException(403,"Publisher only")
    with db() as c:
        q=project(c,p,user,True)
        row=c.execute("SELECT external FROM publish WHERE project=? AND revision=? AND platform=? AND state='published'",(p,q["revision"],platform)).fetchone()
        if not row: raise HTTPException(404,"Published media unavailable")
    fields=[x.strip() for x in os.getenv("META_"+platform.upper()+"_INSIGHT_FIELDS","").split(",") if x.strip()]
    if not fields or len(fields)>10 or any(not x.replace("_","").isalnum() for x in fields): raise HTTPException(409,"Configure supported insight metrics")
    try: return {"source":"meta_graph_api","data":meta.insight(row["external"],platform,fields)}
    except Exception: raise HTTPException(502,"Meta insights unavailable")

@app.get("/api/muse/capabilities")
def muse_capabilities(user:User):
    from . import muse
    return {"provider":os.getenv("LLM_PROVIDER","generic"),"model_api_key_configured":bool(muse.api_key()),
        "director":muse.WONDER,"creative":muse.SPARK,"workers":muse.EMBER,
        "image":muse.IMAGE,"transcribe":muse.TRANSCRIBE,"segmentation":muse.SAM,
        "media_enabled":os.getenv("MUSE_MEDIA_LIVE")=="1","vibes":"manual_handoff"}

@app.post("/api/projects/{p}/muse/segment")
def muse_segment(p:str,b:SegmentRequest,user:User):
    from . import muse
    if not b.confirm:raise HTTPException(409,"Confirm external processing and possible charge")
    with db() as c:
        q=project(c,p,user,True);brief=Brief.model_validate_json(q["brief"]);rights(brief)
        if q["revision"]!=b.revision or b.asset_id not in brief.asset_ids:raise HTTPException(404,"Current revision asset unavailable")
        a=c.execute("SELECT path FROM assets WHERE id=? AND owner=?",(b.asset_id,user)).fetchone()
        if not a:raise HTTPException(404,"Asset unavailable")
        path=ROOT/"assets"/a["path"]
    try:result=muse.segment_image(path,b.concept)
    except Exception:raise HTTPException(502,"Segmentation unavailable; inspect provider before retrying")
    with db(True) as c:
        q=project(c,p,user,True)
        if q["revision"]!=b.revision:raise HTTPException(409,"Revision changed")
        audit(c,p,user,"muse_segment",{"revision":b.revision,"asset":b.asset_id})
    return result

@app.post("/api/projects/{p}/muse/transcribe")
def muse_transcription(p:str,b:MuseRequest,user:User):
    from . import muse
    if not b.confirm:raise HTTPException(409,"Confirm external audio processing and possible charge")
    with db() as c:
        q=project(c,p,user,True);rights(Brief.model_validate_json(q["brief"]))
        if q["revision"]!=b.revision or not q["render"]:raise HTTPException(409,"Current render required")
        path=ROOT/"renders"/q["render"]
    try:result=muse.transcribe_video(path)
    except Exception:raise HTTPException(502,"Transcription unavailable; render must contain audio")
    with db(True) as c:
        q=project(c,p,user,True)
        if q["revision"]!=b.revision:raise HTTPException(409,"Revision changed")
        audit(c,p,user,"muse_transcription",{"revision":b.revision})
    return result|{"srt":muse.srt(result["turns"])}

@app.post("/api/projects/{p}/remix")
def remix_plan(p:str,b:RemixRequest,user:User):
    from .remix import plan_remix
    if not b.confirm:raise HTTPException(409,"Confirm creative model processing")
    with db() as c:
        q=project(c,p,user,True)
        if q["revision"]!=b.revision:raise HTTPException(409,"Revision changed")
        rights(Brief.model_validate_json(q["brief"]))
        plan=load(q["result"])["plan"]
    return plan_remix(plan,b.direction)

@app.get("/api/projects/{p}/vibes")
def vibes_handoff(p:str,user:User):
    from .remix import handoff
    with db() as c:
        q=project(c,p,user,True)
        if q["approved"]!=q["revision"] or not q["render"]:raise HTTPException(409,"Approved render required")
        return handoff(q)

@app.get("/api/projects/{p}/vibes/video")
def vibes_video(p:str,user:User):
    with db() as c:
        q=project(c,p,user,True)
        if q["approved"]!=q["revision"] or not q["render"]:raise HTTPException(409,"Approved render required")
        return FileResponse(ROOT/"renders"/q["render"],media_type="video/mp4",filename="creator-vibes-handoff.mp4",headers={"Cache-Control":"private, no-store"})
