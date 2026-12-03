# Agentic Entertainment and Creator Intelligence OS for Meta

**Independent engineering project · Five creative experiences · Native LangGraph · Governed social distribution**

A Meta-oriented adaptation of the CineVerse concept: original personalized stories, agent-assisted production, collaborative premieres, episodic Reels and nostalgic storytelling. Built as a runnable private-pilot reference, not an official Meta product or production-certified service.

![Platform architecture](docs/graphics/01-platform.svg)

## Five integrated experiences

| Experience | Implemented path | Meta adaptation |
|---|---|---|
| Personalized AI Cinema | Original cast, preferences, authorized stills, multi-scene storyboard | AI-assisted social cinema; Meta AI/Vibes extension proposed |
| Autonomous AI Film Studio | Director synthesis, camera/audio cues, review, local render | Operator Edits MCP bridge |
| Social AI Cinema | Registered-user invitations, comments, ending votes, host-controlled sync | Private social premieres; no Messenger API claimed |
| Agentic Reels Universe | Vertical 720×1280 previews, episodic continuity, 60-second constraint | Facebook Page and Instagram Reels publishing adapters |
| Nostalgia Cinema | User-supplied era and memories, authorized photos, original world bible | Memories-inspired experience without private Facebook data access |

### Personalized AI Cinema
![Personalized cinema](docs/graphics/03-personalized-cinema.svg)

### Autonomous Film Studio
![Film studio](docs/graphics/04-film-studio.svg)

### Social AI Cinema
![Social cinema](docs/graphics/05-social-cinema.svg)

### Agentic Reels Universe
![Reels universe](docs/graphics/06-reels-universe.svg)

### Nostalgia Cinema
![Nostalgia](docs/graphics/07-nostalgia.svg)

## Agent runtime

![Native LangGraph runtime](docs/graphics/02-agent-runtime.svg)

Five parallel craft-guidance nodes join at a director synthesizer, followed by typed validation, deterministic quality checks and a bounded repair loop. A configured OpenAI-compatible LLM produces structured plans; an explicitly labeled local rules path runs without credentials. The branch nodes provide guidance rather than independently calling an LLM. Prior world-bible context is persisted and passed into subsequent revisions.

## Creator distribution and governance

![Publishing workflow](docs/graphics/09-meta-publishing.svg)

![Governance](docs/graphics/08-governance.svg)

Owner-only revision approval, project membership authorization, rights and likeness attestations, expiring export links, durable publish intent and fail-closed handling of ambiguous external mutations. Live Meta publishing is disabled by default. No automatic retries of publishing mutations. AI-assisted output is labeled; actual platform disclosure and rights requirements must be verified.

![Data model](docs/graphics/10-memory-social-data.svg)

## Run locally

Requires Docker Compose or Python 3.12, FFmpeg and DejaVu fonts.

```bash
cp .env.example .env
# Edit .env: set distinct random CREATOR_KEYS, leave live publishing off.
docker compose up --build
```

Open http://127.0.0.1:8000. Enter a configured token, choose an experience, generate a plan, render a private preview, invite a registered collaborator, vote, review and approve. The API schema is at /docs. Local development instructions and live setup: [runbook](docs/RUNBOOK.md).

## Code map

| Module | Responsibility |
|---|---|
| [creator/models.py](creator/models.py) | Typed requests, modes and scene contracts |
| [creator/runtime.py](creator/runtime.py) | Native graph, craft branches, join, quality repair |
| [creator/store.py](creator/store.py) | SQLite WAL, scoped projects, social state, audit |
| [creator/render.py](creator/render.py) | Pillow + FFmpeg storyboard rendering |
| [creator/meta.py](creator/meta.py) | Meta publishing and insights helper |
| [creator/edits.py](creator/edits.py) | Explicit local MCP discovery and tool invocation |
| [creator/api.py](creator/api.py) | Authorization, lifecycle, collaboration, approvals, analytics |
| [web/](web/) | Responsive five-mode creator workspace |
| [tests/](tests/) | Experience, authorization, social, approval and metrics test cases |

![Deployment roadmap](docs/graphics/11-deployment.svg)

## Implementation boundaries

The local code supports five experiences, original story planning, still-image uploads, storyboard video output, project-level collaboration, approval, and manual creator metrics. It does not generate photorealistic movies, synthetic celebrity actors, audio, native Meta AI/Vibes/Horizon experiences or access Facebook personal memories. Edits integration is a generic operator MCP bridge, not a verified Edits-specific workflow. Live Graph API adapters require eligible accounts, approved permissions, public HTTPS media access and real contract tests. Creator insights API helper is not integrated into the UI; manual aggregate metrics are. No authentication federation, durable work queue, automated moderation, deletion workflow, multi-node deployment or production load/security validation is claimed.

The included tests and CI are supplied for verification; do not treat their presence as a passing run. See [detailed architecture](docs/ARCHITECTURE.md) and [runbook](docs/RUNBOOK.md) for technical rationale, deployment gates and failure handling.

This is independent work and is not affiliated with or endorsed by Meta. Use only original or licensed materials and obtain consent for identifiable people. Do not publish protected characters or likenesses without appropriate rights.
