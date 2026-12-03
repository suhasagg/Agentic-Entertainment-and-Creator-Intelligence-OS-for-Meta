from enum import Enum
from typing import Annotated
from pydantic import BaseModel, Field, HttpUrl

class Experience(str, Enum):
    cinema = "personalized_cinema"
    studio = "film_studio"
    social = "social_cinema"
    reels = "reels_universe"
    nostalgia = "nostalgia"

class Brief(BaseModel):
    experience: Experience
    title: str = Field(min_length=1, max_length=100)
    premise: str = Field(min_length=5, max_length=2000)
    genre: str = Field(default="adventure", max_length=80)
    era: str = Field(default="present day", max_length=80)
    characters: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(default_factory=list, max_length=8)
    preferences: list[Annotated[str, Field(min_length=1, max_length=100)]] = Field(default_factory=list, max_length=10)
    continuity: str = Field(default="", max_length=1000)
    rights_attested: bool = False
    likeness_consent_attested: bool = False
    original_or_licensed: bool = False
    asset_ids: list[Annotated[str, Field(pattern=r'^[0-9a-f]{32} = Field(default_factory=list, max_length=8)
    scenes: int = Field(default=4, ge=2, le=8)

class Scene(BaseModel):
    title: str = Field(min_length=1, max_length=90)
    action: str = Field(min_length=1, max_length=350)
    camera: str = Field(min_length=1, max_length=120)
    audio: str = Field(min_length=1, max_length=120)
    seconds: int = Field(ge=2, le=8)

class Plan(BaseModel):
    logline: str = Field(min_length=1, max_length=300)
    world_bible: str = Field(min_length=1, max_length=1000)
    scenes: list[Scene] = Field(min_length=2, max_length=8)
    caption: str = Field(max_length=1000)
    alternatives: list[str] = Field(min_length=2, max_length=4)
    continuity_notes: list[str] = Field(default_factory=list, max_length=8)
    disclosure: str = "AI-assisted creative production"

class Invite(BaseModel):
    user: str = Field(min_length=1, max_length=64)

class Comment(BaseModel):
    text: str = Field(min_length=1, max_length=500)

class Vote(BaseModel):
    option: int = Field(ge=0, le=3)

class Playback(BaseModel):
    position: float = Field(ge=0, le=600)
    playing: bool

class Approval(BaseModel):
    revision: int = Field(ge=1)
    confirm_rights: bool
    confirm_distribution: bool

class Publish(BaseModel):
    platform: str = Field(pattern="^(facebook|instagram)$")
    revision: int = Field(ge=1)
    confirm: bool

class Metrics(BaseModel):
    views: int = Field(ge=0)
    likes: int = Field(ge=0)
    shares: int = Field(ge=0)
    watch_seconds: float = Field(ge=0)
)]] = Field(default_factory=list, max_length=8)
    scenes: int = Field(default=4, ge=2, le=8)

class Scene(BaseModel):
    title: str = Field(min_length=1, max_length=90)
    action: str = Field(min_length=1, max_length=350)
    camera: str = Field(min_length=1, max_length=120)
    audio: str = Field(min_length=1, max_length=120)
    seconds: int = Field(ge=2, le=8)

class Plan(BaseModel):
    logline: str = Field(min_length=1, max_length=300)
    world_bible: str = Field(min_length=1, max_length=1000)
    scenes: list[Scene] = Field(min_length=2, max_length=8)
    caption: str = Field(max_length=1000)
    alternatives: list[str] = Field(min_length=2, max_length=4)
    continuity_notes: list[str] = Field(default_factory=list, max_length=8)
    disclosure: str = "AI-assisted creative production"

class Invite(BaseModel):
    user: str = Field(min_length=1, max_length=64)

class Comment(BaseModel):
    text: str = Field(min_length=1, max_length=500)

class Vote(BaseModel):
    option: int = Field(ge=0, le=3)

class Playback(BaseModel):
    position: float = Field(ge=0, le=600)
    playing: bool

class Approval(BaseModel):
    revision: int = Field(ge=1)
    confirm_rights: bool
    confirm_distribution: bool

class Publish(BaseModel):
    platform: str = Field(pattern="^(facebook|instagram)$")
    revision: int = Field(ge=1)
    confirm: bool

class Metrics(BaseModel):
    views: int = Field(ge=0)
    likes: int = Field(ge=0)
    shares: int = Field(ge=0)
    watch_seconds: float = Field(ge=0)

class JobRequest(BaseModel):
    kind: str = Field(pattern="^(render|assemble|image|video|voice|music)$")
    scene: int = Field(default=0,ge=0,le=7)
    revision: int = Field(ge=1)
    confirm: bool
