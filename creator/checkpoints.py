"""Durable human approval graph. Checkpoints are separate from creative memory."""
import os
from contextlib import contextmanager
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.types import interrupt,Command
from .store import ROOT

class Review(TypedDict,total=False):
    project: str
    revision: int
    render: str
    approved: bool

def review(s):
    answer=interrupt({"kind":"render_review","project":s["project"],"revision":s["revision"],
                      "render":s["render"],"required":["confirm_rights","confirm_distribution"]})
    return {"approved":bool(isinstance(answer,dict) and answer.get("confirm_rights") is True and answer.get("confirm_distribution") is True)}

def graph(saver):
    g=StateGraph(Review);g.add_node("review",review);g.add_edge(START,"review");g.add_edge("review",END)
    return g.compile(checkpointer=saver)

@contextmanager
def saver():
    dsn=os.getenv("CHECKPOINT_POSTGRES_DSN")
    if dsn:
        from langgraph.checkpoint.postgres import PostgresSaver
        with PostgresSaver.from_conn_string(dsn) as s:
            # Operator initializes once with python -m creator.checkpoints.
            yield s
    else:
        from langgraph.checkpoint.sqlite import SqliteSaver
        with SqliteSaver.from_conn_string(str(ROOT/"approval-checkpoints.db")) as s:
            yield s

def approval(project,revision,render,answer=None):
    config={"configurable":{"thread_id":f"review:{project}:{revision}"}}
    with saver() as checkpointer:
        g=graph(checkpointer);snap=g.get_state(config)
        if not snap.values:
            g.invoke({"project":project,"revision":revision,"render":render,"approved":False},config)
            snap=g.get_state(config)
        if snap.values.get("render")!=render: raise ValueError("Checkpoint render mismatch")
        if answer is None:
            return {"pending":bool(snap.next),"approved":bool(snap.values.get("approved"))}
        if snap.next:
            result=g.invoke(Command(resume=answer),config)
            return {"pending":False,"approved":result.get("approved") is True}
        return {"pending":False,"approved":snap.values.get("approved") is True}

if __name__=="__main__":
    with saver() as s: s.setup()
