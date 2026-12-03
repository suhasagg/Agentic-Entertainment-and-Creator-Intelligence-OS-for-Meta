"""Master graph: Command routing, five child graphs, dynamic Send and bounded replanning."""
import os
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from .models import Brief, Plan
from .agents.registry import DOMAINS
from .agents.domains import execute_domain, evaluate_domain
from .agents.model import structured, configured, model_label

class State(TypedDict,total=False):
    brief: dict
    memory: str
    direction: str
    craft: list[dict]
    plan: dict
    issues: list[str]
    assessments: list[dict]
    attempts: int
    selected: list[str]
    trace: list[str]
    provider: str
    director_model: str|None
    review_required: bool

DIRECTIVES = {
    "personalized_cinema": "Make the consenting cast central; use preferences and original roles.",
    "film_studio": "Create a shot-by-shot director plan with production and editing cues.",
    "social_cinema": "Create branching endings for group voting and shared premieres.",
    "reels_universe": "Vertical episodic story; strong hook, recurring character continuity, cliffhanger.",
    "nostalgia": "Era-appropriate original story, memories as inspiration, no unauthorized reconstruction."
}


def supervisor(s) -> Command[Literal["personalized_cinema","film_studio","social_cinema","reels_universe","nostalgia"]]:
    domain=Brief.model_validate(s["brief"]).experience.value
    return Command(goto=domain,update={"direction":DIRECTIVES[domain],
        "trace":s.get("trace",[])+["supervisor/intake" if not s.get("attempts") else "supervisor/replan"]})

def domain_node(domain):
    def run(s):
        craft=execute_domain(s,domain)
        return {"craft":craft,"trace":s["trace"]+["domain/"+domain]+[x["role"] for x in craft]}
    return run

def fallback(s):
    b = Brief.model_validate(s["brief"])
    beats = {
        "personalized_cinema": ["Meet the hero", "Personal quest", "Discovery", "Difficult choice", "Unexpected ally", "Final challenge", "Aftermath"],
        "film_studio": ["Establishing shot", "Inciting incident", "Rising tension", "Midpoint", "Reversal", "Climax", "Aftermath"],
        "social_cinema": ["Meet the ensemble", "Shared mission", "Discovery", "Group decision", "Conflict", "Turning point", "Branching choice"],
        "reels_universe": ["Cold open", "Reveal", "First obstacle", "Surprise", "Escalation", "Twist", "Cliffhanger"],
        "nostalgia": ["Memory opening", "Return to the era", "Familiar place", "Rediscovery", "Time capsule", "Reconnection", "Reflection"],
    }[b.experience.value]
    names = (", ".join(b.characters) or "An original protagonist")[:100]
    direction = s["direction"]
    scenes = []
    for i in range(b.scenes):
        title = beats[i] if i < b.scenes - 1 else ("Next episode" if b.experience.value == "reels_universe" else "Resolution")
        scenes.append({"title": title, "action": f"{names}: {title.lower()} in {b.era}. {b.premise[:190]}"[:350],
            "camera": (["Vertical hook close-up", "Vertical tracking shot", "Portrait detail", "Vertical reveal"] if b.experience.value == "reels_universe" else ["Wide establishing shot", "Medium tracking shot", "Close-up", "Slow reveal"])[i%4],
            "audio": ["Original ambient score", "Original rhythmic motif", "Quiet dialogue cue"][i%3],
            "seconds": 3 if b.experience.value == "reels_universe" else 5})
    return Plan(logline=f"{b.title}: {b.premise[:180]}",
        world_bible=f"{b.genre}; {b.era}; cast: {names}; {direction} Preferences: {', '.join(b.preferences)[:250]}"[:1000],
        scenes=scenes, caption=f"{b.title} | AI-assisted original story",
        alternatives=(["The team chooses reconciliation", "The team follows the mystery"] if b.experience.value == "social_cinema" else ["Hopeful resolution", "Unexpected discovery"]),
        continuity_notes=[(b.continuity or s.get("memory") or "Maintain cast, setting and timeline.")[:350]]).model_dump()


def compose(s):
    default=fallback(s)
    output,used=structured(Plan,"You are the director. Synthesize specialist outputs into an original coherent plan. Do not claim media was generated or rights verified.",
        {"brief":{k:v for k,v in s["brief"].items() if k!="asset_ids"},
         "direction":s["direction"],"specialists":s["craft"],"continuity":s.get("memory","")[:3500],
         "repair":s.get("issues",[])})
    return {"plan":output or default,"provider":"configured_llm" if output else ("local_rules_after_provider_error" if configured() else "local_rules"),
            "director_model":model_label() if output else None,"trace":s["trace"]+["director/synthesis"]}

def evaluate(s):
    b,p=Brief.model_validate(s["brief"]),Plan.model_validate(s["plan"])
    issues=[]
    if len(p.scenes)!=b.scenes: issues.append("Scene count must match brief")
    if len({x.title.casefold() for x in p.scenes})!=len(p.scenes): issues.append("Scene titles must be distinct")
    if b.experience.value=="reels_universe" and sum(x.seconds for x in p.scenes)>60: issues.append("Reels budget exceeded")
    assessments=evaluate_domain(s)
    semantic=[]
    for a in assessments:
        if a["score"] is not None and (a["score"]<75 or (a["role"]=="safety_evaluator" and a["issues"])):
            semantic.extend([a["role"]+": "+str(x)[:240] for x in (a["issues"] or [a["recommendation"]])])
    review=any(a["score"] is None or a["role"]=="safety_evaluator" and (a["score"]<75 or a["issues"]) for a in assessments)
    return {"issues":(issues+semantic)[:16],"assessments":assessments,"review_required":bool(review),
            "trace":s["trace"]+["quality/evaluation"]+[a["role"] for a in assessments]}

def repair(s) -> Command[Literal["supervisor"]]:
    roles=DOMAINS[s["brief"]["experience"]]
    feedback=" ".join(s["issues"]).lower()
    chosen=[]
    for role in roles:
        if any(word in feedback for word in ("continuity","character","timeline")) and role.tool=="memory": chosen.append(role.name)
        if any(word in feedback for word in ("safety","consent","rights")) and role.tool=="rights": chosen.append(role.name)
        if any(word in feedback for word in ("scene","duration","cinematic","pacing")) and role.tool=="format": chosen.append(role.name)
    return Command(goto="supervisor",update={"attempts":s.get("attempts",0)+1,"selected":chosen,
            "trace":s["trace"]+["quality/repair"]})

def route(s):
    return "repair" if s["issues"] and s.get("attempts",0)<2 else "done"

def build(checkpointer=None):
    g=StateGraph(State);g.add_node("supervisor",supervisor)
    for domain in DOMAINS:
        g.add_node(domain,domain_node(domain));g.add_edge(domain,"compose")
    g.add_node("compose",compose);g.add_node("evaluate",evaluate);g.add_node("repair",repair)
    g.add_edge(START,"supervisor");g.add_edge("compose","evaluate")
    g.add_conditional_edges("evaluate",route,{"repair":"repair","done":END})
    return g.compile(checkpointer=checkpointer)
GRAPH=build()

def generate(brief,memory=""):
    initial={"brief":brief.model_dump(mode="json"),"memory":memory,"trace":[],"craft":[],"attempts":0,"selected":[]}
    # Planning runs are bounded, and application state is persisted transactionally at completion.
    s=GRAPH.invoke(initial,config={"recursion_limit":32,"max_concurrency":5})
    if s["issues"]:
        # Fail closed on unresolved model/structural findings. Never mark this output approved.
        raise ValueError("Quality gate failed: "+"; ".join(s["issues"])[:800])
    return {k:s[k] for k in ("plan","provider","trace","craft","assessments","review_required","attempts","director_model")}
