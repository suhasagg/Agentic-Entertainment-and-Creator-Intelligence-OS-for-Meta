"""Typed deterministic execution agents. Models cannot invoke external mutations.
Application service owns authorization, revision binding, and explicit confirmation.
"""
from dataclasses import dataclass
from .models import Brief

@dataclass(frozen=True)
class RenderAgent:
    name: str = "rendering"
    def run(self,plan,experience,assets,generated=None):
        if generated is not None:
            from .assembly import assemble
            return assemble(plan,experience,assets,generated)
        from .render import render
        return render(plan,experience,assets)

@dataclass(frozen=True)
class DistributionAgent:
    name: str = "distribution"
    def run(self,platform,url,caption,record):
        from .meta import publish
        return publish(platform,url,caption,record)

@dataclass(frozen=True)
class GovernanceAgent:
    name: str = "governance"
    def check(self,brief:Brief):
        return bool(brief.rights_attested and brief.likeness_consent_attested and brief.original_or_licensed)

@dataclass(frozen=True)
class CreatorIntelligenceAgent:
    name: str = "creator_intelligence"
    def analyze(self,m):
        views=m["views"]
        avg=m["watch_seconds"]/views if views else None
        return {"source":"manual","metrics":m,
                "engagement_rate":(m["likes"]+m["shares"])/views if views else None,
                "average_watch_seconds":avg,
                "recommendations":["Test a stronger opening hook" if avg is not None and avg<5 else "Test a follow-up episode",
                                   "Compare against prior episodes; no audience targeting inferred."]}
