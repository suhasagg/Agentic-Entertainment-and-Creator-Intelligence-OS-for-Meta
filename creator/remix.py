"""Continuity-aware draft planning and manual Vibes handoff. No private Vibes API."""
from pydantic import BaseModel,Field
from .agents.model import structured,model_label
from .store import load
class Remix(BaseModel):
    premise: str=Field(min_length=5,max_length=1000)
    continuity: str=Field(min_length=1,max_length=1000)
    hook: str=Field(min_length=1,max_length=200)
    changes: list[str]=Field(min_length=1,max_length=6)
def plan_remix(plan,direction):
    result,_=structured(Remix,"Suggest an original new episode or remix preserving world continuity. No claims of platform access. Respect rights and consent.",{"world_bible":plan["world_bible"],"logline":plan["logline"],"direction":direction},role="remix")
    if result:return result|{"provider":"configured_llm","model":model_label("remix"),"draft_only":True}
    return Remix(premise=(plan["logline"]+"; "+direction)[:1000],continuity=plan["world_bible"],hook="A new chapter begins",changes=["Preserve the original world rules","Review all changes before revising"]).model_dump()|{"provider":"local_rules","model":None,"draft_only":True}
def handoff(row):
    p=load(row["result"])["plan"];b=load(row["brief"])
    return {"platform":"Vibes","status":"manual_handoff_only","revision":row["revision"],"title":b["title"],
        "caption":p["caption"]+" | AI-assisted creative production","remix_prompt":p["logline"],"world_bible":p["world_bible"],
        "format_hint":"9:16 preferred; verify eligibility in the actual Vibes interface",
        "instructions":"Download approved video; use as a reference or import only if your Vibes client supports it. No native posting or guaranteed import."}
