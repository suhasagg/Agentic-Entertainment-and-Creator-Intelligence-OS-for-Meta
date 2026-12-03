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
from . import meta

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
    if not (b.rights_attested and b.likeness_consent_attested and b.original_or_licensed):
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
        rev=old["revision"]; memory=load(old["result"])["plan"]["world_bible"]
    result=run(b,memory)
    with db(True) as c:
        old=project(c,p,user,True)
        if old["revision"]!=rev: raise HTTPException(409,"Revision changed")
        if c.execute("SELECT 1 FROM publish WHERE project=? AND state NOT IN ('published','manual_reconciliation')",(p,)).fetchone(): raise HTTPException(409,"Publishing in progress")
        c.execute("UPDATE projects SET brief=?,result=?,revision=revision+1,approved=0,render=NULL,updated=? WHERE id=?",(dump(b.model_dump(mode="json")),dump(result),now(),p))
        c.execute("DELETE FROM exports WHERE project=?",(p,))
        c.execute("DELETE FROM playback WHERE project=?",(p,))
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
def render_project(p:str,user:User):
    with db() as c:
        q=project(c,p,user,True);b=Brief.model_validate_json(q["brief"]);rights(b)
        rev=q["revision"];plan=load(q["result"])["plan"]
        paths=[ROOT/"assets"/c.execute("SELECT path FROM assets WHERE id=? AND owner=?",(a,user)).fetchone()["path"] for a in b.asset_ids]
        if q["render"]: return view(q)
    try: filename=render(plan,b.experience.value,paths)
    except (OSError,subprocess.SubprocessError): raise HTTPException(503,"Local FFmpeg render failed")
    with db(True) as c:
        q=project(c,p,user,True)
        if q["revision"]!=rev or q["render"]:
            (ROOT/"renders"/filename).unlink(missing_ok=True)
            if q["revision"]!=rev: raise HTTPException(409,"Revision changed")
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
        c.execute("UPDATE projects SET approved=revision WHERE id=?",(p,))
        audit(c,p,user,"approved",{"revision":b.revision})
        return view(project(c,p,user))

@app.post("/api/projects/{p}/publish")
def publish(p:str,b:Publish,user:User):
    if not b.confirm or user!=os.getenv("META_PUBLISHER"): raise HTTPException(403,"Configured publisher confirmation required")
    try: meta.config(b.platform)
    except meta.MetaError as e: raise HTTPException(409,str(e))
    base=os.getenv("PUBLIC_BASE_URL","").rstrip("/")
    parsed=urlsplit(base)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment: raise HTTPException(409,"Configure public HTTPS media origin")
    with db(True) as c:
        q=project(c,p,user,True)
        if q["revision"]!=b.revision or q["approved"]!=b.revision or not q["render"]: raise HTTPException(409,"Current rendered revision must be approved")
        old=c.execute("SELECT state,external FROM publish WHERE project=? AND revision=? AND platform=?",(p,b.revision,b.platform)).fetchone()
        if old: return dict(old)
        token=secrets.token_urlsafe(32)
        c.execute("INSERT INTO exports VALUES(?,?,?,?)",(token,p,b.revision,now()+3600))
        c.execute("INSERT INTO publish VALUES(?,?,?,?,NULL,NULL)",(p,b.revision,b.platform,"started"))
        caption=load(q["result"])["plan"]["caption"]+" | AI-assisted storyboard preview"
        audit(c,p,user,"publish_started",{"platform":b.platform,"revision":b.revision})
    def record(state,external):
        with db(True) as c: c.execute("UPDATE publish SET state=?,external=? WHERE project=? AND revision=? AND platform=?",(state,external,p,b.revision,b.platform))
    try:
        external=meta.publish(b.platform,base+"/export/"+token,caption,record)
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
        m=load(q["values_json"]);views=m["views"]
        return {"source":"manual","metrics":m,"engagement_rate":(m["likes"]+m["shares"])/views if views else None,
                "average_watch_seconds":m["watch_seconds"]/views if views else None,
                "recommendations":["Test a stronger opening hook" if views and m["watch_seconds"]/views<5 else "Test a follow-up episode","Compare against your own prior episodes; no audience targeting inferred."]}
@app.get("/api/projects/{p}/audit")
def history(p:str,user:User):
    with db() as c:
        project(c,p,user,True)
        return [dict(r) for r in c.execute("SELECT actor,event,details,ts FROM audit WHERE project=? ORDER BY id DESC",(p,))]
