"""Durable job ledger + Redis RQ workers. No automatic paid/external retries."""
import os,json
from .store import db,uid,now,dump,load,project,ROOT,audit

def init(c):
    c.execute("""CREATE TABLE IF NOT EXISTS creator_jobs(id TEXT PRIMARY KEY,
      project TEXT REFERENCES projects(id) ON DELETE CASCADE, owner TEXT, revision INTEGER,
      kind TEXT, scene INTEGER, state TEXT, external TEXT, artifact TEXT, error TEXT,
      updated REAL, UNIQUE(project,revision,kind,scene))""")

def queue():
    from redis import Redis
    from rq import Queue
    return Queue("creator",connection=Redis.from_url(os.environ["REDIS_URL"]),default_timeout=1000)

def submit(p,user,kind,scene,revision):
    from fastapi import HTTPException
    with db() as c: project(c,p,user,True)
    if not os.getenv("REDIS_URL"): raise HTTPException(409,"Configure Redis worker")
    if kind in ("render","assemble"): scene=0
    if kind=="muse_image":
        from .muse import configured,MuseError
        try: configured()
        except MuseError as e: raise HTTPException(409,str(e))
    elif kind not in ("render","assemble"):
        from .media import configured,MediaError
        try: configured(kind)
        except MediaError as e: raise HTTPException(409,str(e))
    with db(True) as c:
        init(c);q=project(c,p,user,True)
        if q["revision"]!=revision: raise HTTPException(409,"Revision changed")
        if kind not in ("render","assemble") and not 0<=scene<len(load(q["result"])["plan"]["scenes"]): raise HTTPException(422,"Scene not found")
        existing=c.execute("SELECT * FROM creator_jobs WHERE project=? AND revision=? AND kind=? AND scene=?",(p,revision,kind,scene)).fetchone()
        if existing: return public(existing)
        j=uid();c.execute("INSERT INTO creator_jobs VALUES(?,?,?,?,?,?,'queued',NULL,NULL,NULL,?)",(j,p,user,revision,kind,scene,now()))
        audit(c,p,user,"job_queued",{"kind":kind,"job":j,"revision":revision})
    try: queue().enqueue("creator.jobs.execute",j,job_id=j,job_timeout=1000,result_ttl=86400,failure_ttl=604800)
    except Exception:
        # The SQL row remains authoritative; queue delivery may have occurred.
        with db(True) as c:
            c.execute("UPDATE creator_jobs SET state='dispatch_unknown',error='Inspect Redis before redispatch',updated=? WHERE id=? AND state='queued'",(now(),j))
        raise HTTPException(503,"Queue dispatch uncertain; inspect job ledger")
    with db() as c:return public(c.execute("SELECT * FROM creator_jobs WHERE id=?",(j,)).fetchone())

def public(row):
    return {k:row[k] for k in ("id","project","revision","kind","scene","state","external","error","updated")}|{"artifact_ready":bool(row["artifact"])}

def execute(j):
    with db(True) as c:
        init(c);row=c.execute("SELECT * FROM creator_jobs WHERE id=?",(j,)).fetchone()
        if not row or row["state"] not in ("queued","dispatch_unknown"): return
        q=project(c,row["project"],row["owner"],True)
        if q["revision"]!=row["revision"]:
            c.execute("UPDATE creator_jobs SET state='stale',updated=? WHERE id=?",(now(),j));return
        c.execute("UPDATE creator_jobs SET state='running',updated=? WHERE id=?",(now(),j))
        row=dict(row);plan=load(q["result"])["plan"];experience=load(q["brief"])["experience"]
    def record(external):
        with db(True) as c:c.execute("UPDATE creator_jobs SET external=?,updated=? WHERE id=?",(external,now(),j))
    artifact=None
    try:
        if row["kind"] in ("render","assemble"):
            from .api import render_project
            render_project(row["project"],row["owner"],expected_revision=row["revision"],use_generated=row["kind"]=="assemble")
        elif row["kind"]=="muse_image":
            from .muse import generate_image
            scene=plan["scenes"][row["scene"]]
            artifact=generate_image(scene["action"]+" "+scene["camera"],experience=="reels_universe")
        else:
            from .media import generate
            scene=plan["scenes"][row["scene"]]
            prompt={"image":scene["action"]+" "+scene["camera"],"video":scene["action"]+" "+scene["camera"],
                    "voice":"Original fictional narration: "+scene["action"],"music":"Original instrumental score: "+scene["audio"]}[row["kind"]]
            artifact=generate(row["kind"],prompt,record)
        with db(True) as c:
            q=project(c,row["project"],row["owner"],True)
            stale=q["revision"]!=row["revision"]
            if stale and artifact: (ROOT/"generated"/artifact).unlink(missing_ok=True);artifact=None
            c.execute("UPDATE creator_jobs SET state=?,artifact=?,updated=? WHERE id=?",("stale" if stale else "succeeded",artifact,now(),j))
            audit(c,row["project"],row["owner"],"job_finished",{"job":j,"stale":stale})
    except Exception:
        with db(True) as c:
            c.execute("UPDATE creator_jobs SET state=?,error=?,updated=? WHERE id=?",
                ("failed" if row["kind"] in ("render","assemble") else "manual_reconciliation","Check worker/provider; no automatic retry",now(),j))
        raise
