"""Five separately compiled child graphs with dynamic Send fan-out."""
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from .registry import DOMAINS, ALL_ROLES, EVALUATORS
from .model import specialist, assess

class Child(TypedDict,total=False):
    brief: dict
    memory: str
    plan: dict
    issues: list[str]
    attempts: int
    selected: list[str]
    role: str
    results: Annotated[list[dict],operator.add]

def build_child(roles, evaluation=False):
    ids=tuple(r.name for r in roles)
    def dispatch(s):
        selected=[r for r in ids if not s.get("selected") or r in s["selected"]]
        if not selected: selected=list(ids)
        return [Send("worker",{"role":r,"brief":s["brief"],"memory":s.get("memory",""),
            "plan":s.get("plan",{}),"issues":s.get("issues",[]),"attempts":s.get("attempts",0)}) for r in selected]
    def worker(s):
        role=ALL_ROLES[s["role"]]
        return {"results":[assess(role,s) if evaluation else specialist(role,s)]}
    def join(s):
        return {"results":[]}  # reducer preserves all parallel worker results
    g=StateGraph(Child)
    g.add_node("worker",worker);g.add_node("join",join)
    g.add_conditional_edges(START,dispatch,["worker"])
    g.add_edge("worker","join");g.add_edge("join",END)
    return g.compile()

DOMAIN_GRAPHS={name:build_child(roles) for name,roles in DOMAINS.items()}
EVALUATION_GRAPH=build_child(EVALUATORS,True)

def execute_domain(state,domain):
    selected=state.get("selected",[])
    result=DOMAIN_GRAPHS[domain].invoke({"brief":state["brief"],"memory":state.get("memory",""),
        "issues":state.get("issues",[]),"attempts":state.get("attempts",0),"selected":selected,"results":[]},
        config={"max_concurrency":5})
    merged={x["role"]:x for x in state.get("craft",[])}
    merged.update({x["role"]:x for x in result["results"]})
    return sorted(merged.values(),key=lambda x:x["role"])

def evaluate_domain(state):
    return sorted(EVALUATION_GRAPH.invoke({"brief":state["brief"],"memory":state.get("memory",""),
        "plan":state["plan"],"results":[]},config={"max_concurrency":4})["results"],key=lambda x:x["role"])
