import os
from creator import muse
from creator.models import Brief,Experience
from creator.remix import handoff
def test_latest_muse_routes(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER","muse")
    monkeypatch.setenv("MODEL_API_KEY","not-a-real-key")
    assert muse.route("director").model=="muse-wonder-1.0"
    assert muse.route("continuity_evaluator").model=="muse-spark-1.3"
    assert muse.route("casting").model=="muse-ember-1.0"
    assert muse.route("director").base=="https://api.meta.ai/v1"
def test_no_implicit_paid_media(monkeypatch):
    import pytest
    monkeypatch.setenv("MUSE_MEDIA_LIVE","0")
    with pytest.raises(muse.MuseError):muse.configured()
def test_srt():
    assert muse.srt([{"startMs":1200,"endMs":2500,"transcript":"Hello"}])=="1\n00:00:01,200 --> 00:00:02,500\nHello\n"
def test_brief_asset_id():
    import pytest
    from pydantic import ValidationError
    with pytest.raises(ValidationError):Brief(experience=Experience.cinema,title="Test",premise="Original story",asset_ids=["bad"])
def test_muse_image_request(monkeypatch,tmp_path):
    from creator import store
    import io,base64
    from PIL import Image
    monkeypatch.setattr(store,"ROOT",tmp_path)
    buf=io.BytesIO();Image.new("RGB",(32,32)).save(buf,"PNG")
    def fake(path,**kwargs):
        assert path=="/images/generations"
        assert kwargs["json"]["model"]=="muse-image-1.0"
        assert kwargs["json"]["size"]=="720x1280"
        return {"data":[{"b64_json":base64.b64encode(buf.getvalue()).decode()}]}
    monkeypatch.setattr(muse,"request",fake)
    result=muse.generate_image("Original fictional scene",True)
    assert (tmp_path/"generated"/result).exists()

def test_muse_evaluator_calls_spark(monkeypatch):
    from creator.agents import model
    from creator.agents.registry import EVALUATORS
    seen=[]
    monkeypatch.setenv("LLM_PROVIDER","muse")
    monkeypatch.setenv("MODEL_API_KEY","not-real")
    def fake(schema,instruction,payload,state=None,allowed_tool=None,role="director"):
        seen.append(role)
        return {"score":91,"issues":[],"recommendation":"Review output"},[]
    monkeypatch.setattr(model,"structured",fake)
    b=Brief(experience=Experience.cinema,title="Test",premise="Original story")
    result=model.assess(EVALUATORS[0],{"brief":b.model_dump(mode="json"),"plan":{}})
    assert seen==[EVALUATORS[0].name]
    assert result["model"]=="muse-spark-1.3"

def test_vibes_manual_only():
    import json
    row={"revision":2,"brief":json.dumps({"title":"Aurora"}),"result":json.dumps({"plan":{"caption":"Original","logline":"An adventure","world_bible":"Fictional world"}})}
    result=handoff(row)
    assert result["status"]=="manual_handoff_only"
    assert result["revision"]==2

def test_meta_connector_requires_audience(monkeypatch):
    import asyncio
    from creator import meta_connector
    monkeypatch.setenv("CONNECTOR_ISSUER","https://issuer.example")
    monkeypatch.setenv("CONNECTOR_RESOURCE_URL","https://creator.example/mcp")
    monkeypatch.setenv("CONNECTOR_INTROSPECTION_URL","https://issuer.example/introspect")
    monkeypatch.setenv("CONNECTOR_CLIENT_ID","client")
    monkeypatch.setenv("CONNECTOR_CLIENT_SECRET","secret")
    class Response:
        def raise_for_status(self):pass
        def json(self):return {"active":True,"iss":"https://issuer.example","aud":["https://other.example"],"scope":"creator.read","exp":9999999999,"sub":"a"}
    class Client:
        def __init__(self,*a,**kw):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*a):pass
        async def post(self,*a,**kw):return Response()
    monkeypatch.setattr(meta_connector.httpx,"AsyncClient",Client)
    assert asyncio.run(meta_connector.Verifier().verify_token("token")) is None
