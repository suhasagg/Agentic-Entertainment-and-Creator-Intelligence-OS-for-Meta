import pytest
from creator.models import Brief, Experience
from creator.runtime import generate

@pytest.mark.parametrize("experience",list(Experience))
def test_five_experiences(experience,monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL",raising=False)
    b=Brief(experience=experience,title="Aurora",premise="An original adventure through a city of light",scenes=4)
    result=generate(b)
    assert len(result["plan"]["scenes"])==4
    assert len(result["craft"])==5
    assert "quality/evaluation" in result["trace"]
    assert result["provider"]=="local_rules"
    assert len(set(x["title"] for x in result["plan"]["scenes"]))==4

def test_reels_max_duration(monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL",raising=False)
    b=Brief(experience=Experience.reels,title="Aurora",premise="An original episodic adventure",scenes=8)
    assert sum(s["seconds"] for s in generate(b)["plan"]["scenes"])<=60

@pytest.mark.parametrize("experience", list(Experience))
@pytest.mark.parametrize("count", range(2,9))
def test_all_scene_counts_and_long_cast(experience,count,monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL",raising=False)
    b=Brief(experience=experience,title="Aurora",premise="Original adventure "*20,
            characters=["A"*80,"B"*80],era="E"*80,scenes=count)
    p=generate(b)["plan"]
    assert len(p["scenes"])==count
    assert len({s["title"] for s in p["scenes"]})==count
    assert all(len(s["action"])<=350 for s in p["scenes"])

def test_distinct_domain_agents(monkeypatch):
    from creator.agents.registry import DOMAINS,ALL_ROLES
    from creator.agents.domains import DOMAIN_GRAPHS
    monkeypatch.delenv("LLM_BASE_URL",raising=False)
    assert len(ALL_ROLES)==29
    assert len(DOMAIN_GRAPHS)==5
    for experience in Experience:
        b=Brief(experience=experience,title="Original",premise="An original cinematic adventure")
        r=generate(b)
        assert {a["role"] for a in r["craft"]}=={x.name for x in DOMAINS[experience.value]}
        assert len(r["assessments"])==4
        assert all(a["score"] is None for a in r["assessments"])
        assert r["review_required"]

def test_replan_after_structural_failure(monkeypatch):
    import creator.runtime as rt
    original=rt.structured
    count=0
    def fake(schema,*args,**kwargs):
        nonlocal count
        count+=1
        if count==1:
            b=Brief(experience=Experience.cinema,title="Test",premise="Original adventure",scenes=3)
            return rt.fallback({"brief":b.model_dump(mode="json"),"direction":"test"}),[]
        return None,[]
    monkeypatch.setattr(rt,"structured",fake)
    r=generate(Brief(experience=Experience.cinema,title="Test",premise="Original adventure",scenes=4))
    assert r["attempts"]==1
    assert "supervisor/replan" in r["trace"]
    assert len(r["plan"]["scenes"])==4
