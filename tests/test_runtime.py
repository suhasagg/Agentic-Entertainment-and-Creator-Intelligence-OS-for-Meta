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
