import os, sqlite3, json, time, uuid, re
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

class PostgresConnection:
    """Small compatibility layer for this repository's fixed parameterized SQL.
    No user-provided SQL. Global advisory lock serializes write transactions, matching
    SQLite BEGIN IMMEDIATE semantics. This is not a general SQLite translator.
    """
    def __init__(self,conn): self.conn=conn
    def execute(self,sql,params=()):
        if sql.startswith("PRAGMA"): return None
        sql=re.sub(r"\buser\b",'"user"',sql)
        sql=re.sub(r"\bREAL\b","DOUBLE PRECISION",sql)
        sql=sql.replace("audit(id INTEGER PRIMARY KEY","audit(id BIGSERIAL PRIMARY KEY")
        if sql.startswith("INSERT OR IGNORE INTO "):
            sql=sql.replace("INSERT OR IGNORE INTO ","INSERT INTO ",1)+" ON CONFLICT DO NOTHING"
        return self.conn.execute(sql.replace("?","%s"),params)
    def executescript(self,sql):
        for statement in sql.split(";"):
            if statement.strip(): self.execute(statement.strip())

@contextmanager
def db(write=False):
    dsn=os.getenv("APP_POSTGRES_DSN")
    if dsn:
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(dsn,row_factory=dict_row,connect_timeout=10) as conn:
            if write: conn.execute("SELECT pg_advisory_xact_lock(627145102)")
            yield PostgresConnection(conn)
        return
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
    if not os.getenv("APP_POSTGRES_DSN"):
        with db() as c: c.execute("PRAGMA journal_mode=WAL")
    with db(True) as c:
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
