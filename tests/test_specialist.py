import json
from creator.agents import model
from creator.agents.registry import DOMAINS
from creator.models import Brief,Experience
def test_actual_tool_roundtrip(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL","https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY","test")
    monkeypatch.setenv("LLM_MODEL","test")
    requests=[]
    class Resp:
        def raise_for_status(self):pass
        def json(self):
            if len(requests)==1:return {"choices":[{"message":{"content":None,"tool_calls":[{"id":"t1","type":"function","function":{"name":"brief","arguments":"{}"}}]}}]}
            return {"choices":[{"message":{"content":json.dumps({"summary":"Original narrative","suggestions":["Distinct scene"],"risks":[]})}}]}
    class Client:
        def __init__(self,*a,**kw):pass
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def post(self,*a,**kw):requests.append(kw["json"]);return Resp()
    monkeypatch.setattr(model.httpx,"Client",Client)
    b=Brief(experience=Experience.cinema,title="Aurora",premise="Original story")
    result=model.specialist(DOMAINS["personalized_cinema"][0],{"brief":b.model_dump(mode="json")})
    assert result["provider"]=="configured_llm"
    assert result["tool_calls"]==["brief"]
    assert requests[1]["messages"][-1]["role"]=="tool"
