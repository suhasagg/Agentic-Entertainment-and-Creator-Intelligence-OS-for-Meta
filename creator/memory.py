"""Six scoped, persistent memory layers with bounded retrieval and revision provenance."""
from .store import dump,load,now
LAYERS=("working","episodic","semantic","procedural","personalization","reflective")

def init(c):
    c.execute("""CREATE TABLE IF NOT EXISTS project_memory(
      project TEXT REFERENCES projects(id) ON DELETE CASCADE, layer TEXT NOT NULL,
      revision INTEGER NOT NULL, value TEXT NOT NULL, ts REAL NOT NULL,
      PRIMARY KEY(project,layer,revision))""")

def record(c,project,revision,brief,result):
    init(c);plan=result["plan"]
    entries={
      "working":{"title":brief["title"],"experience":brief["experience"],"scene_count":brief["scenes"]},
      "episodic":{"logline":plan["logline"],"trace":result["trace"],"provider":result["provider"]},
      "semantic":{"world_bible":plan["world_bible"],"continuity_notes":plan["continuity_notes"]},
      "procedural":{"review_required":True,"policy":"owner approval for external effects","max_repairs":2},
      "personalization":{"preferences":brief.get("preferences",[]),"genre":brief["genre"],"era":brief["era"]},
      "reflective":{"assessments":result.get("assessments",[]),"attempts":result.get("attempts",0)},
    }
    for layer,value in entries.items():
        c.execute("INSERT INTO project_memory VALUES(?,?,?,?,?)",(project,layer,revision,dump(value),now()))
    c.execute("DELETE FROM project_memory WHERE project=? AND revision<?",(project,max(1,revision-20)))

def read(c,project):
    init(c)
    rows=c.execute("""SELECT layer,revision,value,ts FROM project_memory m WHERE project=?
       AND revision=(SELECT max(revision) FROM project_memory WHERE project=m.project AND layer=m.layer)
       ORDER BY layer""",(project,))
    return {r["layer"]:{"revision":r["revision"],"value":load(r["value"]),"ts":r["ts"]} for r in rows}

def context(c,project):
    layers=read(c,project)
    return dump({k:layers[k]["value"] for k in ("semantic","personalization","reflective") if k in layers})[:3500]
