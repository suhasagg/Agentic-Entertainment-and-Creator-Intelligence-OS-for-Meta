"""Read-only, scoped tools. A model cannot supply IDs, URLs or arbitrary commands."""
import json
from ..models import Brief

def context_tool(name, state):
    b=Brief.model_validate(state["brief"])
    if name=="brief":
        return {"title":b.title,"premise":b.premise,"genre":b.genre,"era":b.era,"characters":b.characters,"scenes":b.scenes}
    if name=="rights":
        return {"rights_attested":b.rights_attested,"consent_attested":b.likeness_consent_attested,
                "original_or_licensed":b.original_or_licensed,"asset_count":len(b.asset_ids),
                "instruction":"Attestations are not proof. No unauthorized replicas or external effects."}
    if name=="preferences": return {"preferences":b.preferences,"genre":b.genre,"era":b.era}
    if name=="memory": return {"prior_context":str(state.get("memory",""))[:3500],"continuity":b.continuity}
    if name=="format":
        return {"aspect_ratio":"9:16" if b.experience.value=="reels_universe" else "16:9",
                "scene_count":b.scenes,"max_seconds":60 if b.experience.value=="reels_universe" else 64,
                "output":"original creative plan; actual preview uses still images unless approved media is generated"}
    raise ValueError("Tool not permitted")

def tool_spec(name):
    return {"type":"function","function":{"name":name,"description":"Read scoped "+name+" context for this project.",
           "parameters":{"type":"object","properties":{},"additionalProperties":False}}}
