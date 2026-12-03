import os, tempfile
os.environ["DATA_DIR"]=tempfile.mkdtemp(prefix="creator-test-")
os.environ["CREATOR_KEYS"]='{"alice":"alice-test-token-at-least-24-characters","bob":"bob-test-token-at-least-24-characters"}'
os.environ["META_LIVE_PUBLISH"]="0"
os.environ["META_PUBLISHER"]="alice"
from fastapi.testclient import TestClient
from creator.api import app
from creator import store
from creator.api import ROOT
c=TestClient(app)
A={"Authorization":"Bearer alice-test-token-at-least-24-characters"}
B={"Authorization":"Bearer bob-test-token-at-least-24-characters"}
def brief():
    return {"experience":"social_cinema","title":"Aurora","premise":"Original fictional adventure","rights_attested":True,"likeness_consent_attested":True,"original_or_licensed":True}
def create():
    r=c.post("/api/projects",json=brief(),headers=A);assert r.status_code==201,r.text;return r.json()["id"]
def test_auth_and_rights():
    assert c.get("/api/projects").status_code==401
    b=brief();b["rights_attested"]=False
    assert c.post("/api/projects",json=b,headers=A).status_code==409
def test_collaboration_and_isolation():
    p=create();base="/api/projects/"+p
    assert c.get(base,headers=B).status_code==404
    assert c.post(base+"/invite",json={"user":"bob"},headers=A).status_code==200
    assert c.post(base+"/comments",json={"text":"Great opening"},headers=B).status_code==200
    assert c.post(base+"/vote",json={"option":0},headers=B).status_code==200
    assert c.post(base+"/vote",json={"option":1},headers=B).status_code==200
    assert c.get(base+"/social",headers=A).json()["votes"]==[{"option":1,"count":1}]
    assert c.post(base+"/playback",json={"position":5,"playing":True},headers=B).status_code==404
    assert c.post(base+"/revise",json=brief(),headers=A).status_code==200
    assert c.get(base+"/social",headers=B).json()["votes"]==[]
def test_approval_and_publish_disabled():
    p=create();base="/api/projects/"+p
    approval={"revision":1,"confirm_rights":True,"confirm_distribution":True}
    assert c.post(base+"/approve",json=approval,headers=A).status_code==409
    with store.db(True) as db:
        db.execute("UPDATE projects SET render='test.mp4' WHERE id=?",(p,))
    assert c.post(base+"/approve",json=approval,headers=A).status_code==200
    assert c.post(base+"/publish",json={"platform":"instagram","revision":1,"confirm":True},headers=A).status_code==409
    assert c.post(base+"/revise",json=brief(),headers=A).json()["approved"] is False
def test_metrics():
    p=create();base="/api/projects/"+p
    assert c.post(base+"/metrics",json={"views":100,"likes":10,"shares":5,"watch_seconds":400},headers=A).status_code==200
    assert c.get(base+"/intelligence",headers=A).json()["engagement_rate"]==0.15

def test_six_memory_layers_and_access():
    p=create();base="/api/projects/"+p
    r=c.get(base+"/memory",headers=A)
    assert r.status_code==200
    assert set(r.json())=={"working","episodic","semantic","procedural","personalization","reflective"}
    assert c.get(base+"/memory",headers=B).status_code==404
    assert c.post(base+"/revise",json=brief(),headers=A).status_code==200
    assert all(v["revision"]==2 for v in c.get(base+"/memory",headers=A).json().values())

def test_native_checkpoint_review():
    p=create();base="/api/projects/"+p
    with store.db(True) as db:
        db.execute("UPDATE projects SET render='test.mp4' WHERE id=?",(p,))
    assert c.post(base+"/review",headers=A).json()=={"pending":True,"approved":False}
    assert c.post(base+"/approve",json={"revision":1,"confirm_rights":True,"confirm_distribution":True},headers=A).status_code==200
    assert c.post(base+"/review",headers=A).json()=={"pending":False,"approved":True}

def test_job_requires_confirmation():
    p=create();base="/api/projects/"+p
    assert c.post(base+"/jobs",json={"kind":"video","revision":1,"confirm":False},headers=A).status_code==409
    assert c.post(base+"/jobs",json={"kind":"video","revision":1,"confirm":True},headers=B).status_code in (403,404,409)

def test_queued_assembly_dispatch(monkeypatch):
    from creator import jobs
    monkeypatch.setenv("REDIS_URL","redis://invalid")
    calls=[]
    class Queue:
        def enqueue(self,*args,**kwargs): calls.append((args,kwargs))
    monkeypatch.setattr(jobs,"queue",lambda:Queue())
    p=create();base="/api/projects/"+p
    body={"kind":"assemble","scene":5,"revision":1,"confirm":True}
    r=c.post(base+"/jobs",json=body,headers=A)
    assert r.status_code==202,r.text
    assert r.json()["scene"]==0
    assert len(calls)==1
    assert c.post(base+"/jobs",json=body,headers=A).json()["id"]==r.json()["id"]
    assert len(calls)==1
    assert c.get(base+"/jobs",headers=B).status_code==404
