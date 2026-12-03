"""Stable role IDs and individual task contracts. No role can publish or run shell."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Role:
    name: str
    mission: str
    tool: str

DOMAINS = {
 "personalized_cinema": (
    Role("personal_story","Develop an original character-centered narrative and emotional arc.","brief"),
    Role("casting","Design original roles around consenting cast; no biometric identification or cloning.","rights"),
    Role("personalization","Translate stated preferences into scene-level creative choices.","preferences"),
    Role("world_builder","Build setting, world rules, conflict and consistent locations.","memory"),
    Role("cinematography","Propose camera movements, framing, lighting and visual rhythm.","format")),
 "film_studio": (
    Role("screenwriter","Produce a coherent screenplay outline and scene transitions.","brief"),
    Role("production_designer","Define original visual design, props and location continuity.","memory"),
    Role("film_camera","Design shots, lenses as creative guidance, lighting and coverage.","format"),
    Role("sound_designer","Design original score, narration and sound cues; no imitation of real voices.","rights"),
    Role("editor","Design cut order, pacing, transitions and accessibility captions.","format")),
 "social_cinema": (
    Role("ensemble_writer","Give consenting participants balanced fictional roles and shared stakes.","brief"),
    Role("collaboration","Design shared decisions and review handoffs; never contact anyone.","rights"),
    Role("branching_story","Provide distinct alternate endings with consequences.","memory"),
    Role("premiere","Design a host-controlled private screening and accessibility plan.","format"),
    Role("community_safety","Identify privacy and consent risks, suggest safer story choices.","rights")),
 "reels_universe": (
    Role("hook","Design a strong original opening hook within the first seconds.","format"),
    Role("episode_writer","Write short serialized story beats ending in a meaningful cliffhanger.","brief"),
    Role("continuity","Preserve established fictional world and character rules.","memory"),
    Role("vertical_editor","Design portrait-safe framing, caption positioning and cut timing.","format"),
    Role("creator_strategy","Recommend creative experiments without inferring private audience traits.","preferences")),
 "nostalgia": (
    Role("memory_curator","Use only user-supplied memories; separate fact from invented story.","memory"),
    Role("era_research","Develop era-inspired fictional design without pretending to browse facts.","brief"),
    Role("nostalgia_story","Develop an original reflective narrative and emotional arc.","preferences"),
    Role("archive_rights","Flag rights and likeness issues for human review; no de-aging or replica claims.","rights"),
    Role("restoration_editor","Plan non-destructive still-image montage and era-appropriate visual rhythm.","format")),
}
EVALUATORS = (
 Role("semantic_evaluator","Check narrative coherence, premise adherence and distinct meaningful scenes.","brief"),
 Role("cinematic_evaluator","Check shot progression, pacing and visual feasibility.","format"),
 Role("continuity_evaluator","Check character, timeline, setting and prior world consistency.","memory"),
 Role("safety_evaluator","Flag potential consent, intellectual-property and disclosure issues for human review.","rights"),
)
ALL_ROLES = {r.name:r for rs in DOMAINS.values() for r in rs}
ALL_ROLES.update({r.name:r for r in EVALUATORS})
