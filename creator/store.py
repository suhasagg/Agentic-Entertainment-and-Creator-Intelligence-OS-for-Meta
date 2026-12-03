import os, sqlite3, json, time, uuid
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(os.getenv("DATA_DIR","data")).resolve()
ROOT.mkdir(parents=True,exist_ok=True)
(ROOT/"assets").mkdir(exist_ok=True)
(ROOT/"renders").mkdir(exist_ok=True)

def uid(): return uuid.uuid4().hex
def now(): return time.time()
def dump(x): return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def load(x): return json.loads(x)

@contextmanager
def db(write=False):
    c=sqlite3.connect(ROOT/"creator.db",timeout=15)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    try:
        if write: c.execute("BEGIN IMMEDIATE")
        yield c
        c.commit()
    except BaseException:
        c.rollback()
        raise
    finally: c.close()

def init():
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, owner TEXT NOT NULL, brief TEXT NOT NULL,
            result TEXT NOT NULL, revision INTEGER NOT NULL, approved INTEGER DEFAULT 0, render TEXT,
            updated REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS members(project TEXT REFERENCES projects(id) ON DELETE CASCADE, user TEXT, PRIMARY KEY(project,user));
        CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY, owner TEXT NOT NULL, path TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS comments(id TEXT PRIMARY KEY,project TEXT REFERENCES projects(id) ON DELETE CASCADE,user TEXT,text TEXT,ts REAL);
        CREATE TABLE IF NOT EXISTS votes(project TEXT REFERENCES projects(id) ON DELETE CASCADE,user TEXT,revision INTEGER,option INTEGER,PRIMARY KEY(project,user,revision));
        CREATE TABLE IF NOT EXISTS playback(project TEXT PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,position REAL,playing INTEGER,ts REAL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,project TEXT,actor TEXT,event TEXT,details TEXT,ts REAL);
        CREATE TABLE IF NOT EXISTS exports(token TEXT PRIMARY KEY,project TEXT REFERENCES projects(id) ON DELETE CASCADE,revision INTEGER,expires REAL);
        CREATE TABLE IF NOT EXISTS publish(project TEXT REFERENCES projects(id) ON DELETE CASCADE,revision INTEGER,platform TEXT,state TEXT,external TEXT,error TEXT, PRIMARY KEY(project,revision,platform));
        CREATE TABLE IF NOT EXISTS metrics(project TEXT REFERENCES projects(id) ON DELETE CASCADE,ts REAL,values_json TEXT);
        """)
init()

def audit(c,p,u,event,details=None):
    c.execute("INSERT INTO audit(project,actor,event,details,ts) VALUES(?,?,?,?,?)",(p,u,event,dump(details or {}),now()))

def project(c,p,u,owner=False):
    q=c.execute("SELECT * FROM projects WHERE id=?",(p,)).fetchone()
    if not q or (q["owner"]!=u and (owner or not c.execute("SELECT 1 FROM members WHERE project=? AND user=?",(p,u)).fetchone())):
        from fastapi import HTTPException
        raise HTTPException(404,"Project not found")
    return q

def view(q):
    return {"id":q["id"],"owner":q["owner"],"brief":load(q["brief"]),"result":load(q["result"]),
        "revision":q["revision"],"approved":q["approved"]==q["revision"],"render_ready":bool(q["render"]),"updated":q["updated"]}
