# System design and Meta adaptation

This independent reference implementation separates creative planning from irreversible distribution. It does not claim access to Meta internal systems, an official partnership, or production certification.

## Architecture gallery

### Meta-oriented creator platform

![Meta-oriented creator platform](graphics/01-platform.svg)

Independent reference architecture • trust boundary between local workspace and Meta.

### Hierarchical creative workflow

![Hierarchical creative workflow](graphics/02-agent-runtime.svg)

Native LangGraph fan-out, barrier, evaluation and repair.

### Personalized AI Cinema

![Personalized AI Cinema](graphics/03-personalized-cinema.svg)

Consent-controlled casting and private story creation.

### Autonomous AI Film Studio

![Autonomous AI Film Studio](graphics/04-film-studio.svg)

Creative direction, production plan and supervised editing.

### Social AI Cinema

![Social AI Cinema](graphics/05-social-cinema.svg)

Private collaboration, voting and synchronized premiere.

### Agentic Reels Universe

![Agentic Reels Universe](graphics/06-reels-universe.svg)

Persistent episodic story planning and vertical publishing.

### Nostalgia Cinema

![Nostalgia Cinema](graphics/07-nostalgia.svg)

Personal memories become original, era-inspired stories.

### Governance and failure boundaries

![Governance and failure boundaries](graphics/08-governance.svg)

Authorization, consent, revision binding and safe external effects.

### Meta publishing lifecycle

![Meta publishing lifecycle](graphics/09-meta-publishing.svg)

Facebook Page + Instagram professional account • credentials and review required.

### Data and continuity model

![Data and continuity model](graphics/10-memory-social-data.svg)

SQLite WAL • scoped projects, revisions, assets and feedback.

### Deployment and scale roadmap

![Deployment and scale roadmap](graphics/11-deployment.svg)

Runnable single-node reference today • production hardening before internet launch.

## Execution model

FastAPI validates the brief and enforces owner/participant permissions. Native LangGraph starts a supervisor intake, fans out five craft-guidance nodes and joins all five before director synthesis. The nodes contribute instructions; the optional configured LLM synthesizes a single structured plan. This is not five independent LLM calls. The local deterministic path supports offline demos. Typed Pydantic contracts reject malformed model output. Evaluation verifies requested scene count, unique titles and Reels duration; a bounded local repair path re-evaluates.

Each project has a durable current brief, plan, revision and prior-bible context passed to the next revision. It is not a six-store long-term memory implementation. Revision changes invalidate approval, current exports and playback. Comments persist; votes are revision-specific. Rendering uses Pillow and FFmpeg, with optional authorized still images. It does not synthesize live actors, celebrity likenesses, music or dialogue. The rendered output is a labeled storyboard preview.

## Meta integration boundaries

| Surface | Current integration | Remaining dependency |
|---|---|---|
| Facebook Page Reels | Graph API start/upload/finish adapter | Page token, permissions, review and live contract testing |
| Instagram Reels | Facebook Login Graph API container/poll/publish | Linked professional account, permission review, live testing |
| Edits | Generic stdio MCP discovery and explicitly allowed tool call | Installed compatible Mac server and actual schemas |
| Creator insights | Manual metrics UI/API; server-side read helper | Metric permissions and account-specific validation; helper not wired into UI |
| Meta AI/Muse, Vibes, Horizon | Architecture proposals only | Published APIs or partner access |
| Messenger/WhatsApp | External sharing of an authorized link by user is possible outside the app | No messaging API implementation in this release |

The configured model endpoint is generic, not a claim of Muse access. Meta developer MCP is separate from Edits editing MCP. No access to a Facebook user's personal memories, friend graph or private feed is assumed.

## Reliability and security

SQLite serializes mutation transactions with BEGIN IMMEDIATE, WAL and scoped reads. Expensive provider and rendering calls are outside database locks; revision checks reject stale writes. Publishing records intent before calling Meta and stores intermediate remote IDs. Mutations never auto-retry: network ambiguity or a crashed process requires an operator to inspect the remote platform. No automatic reconciliation worker exists. Exports expire after one hour and are revoked on revision changes. They are bearer links: anyone holding one can access the approved media until expiry, so avoid logging them.

A single configured publishing identity is deliberately restricted to one operator. User keys are configured by the deployer, not Meta Login. Do not expose this prototype to arbitrary internet users: add OIDC, verified rights evidence, moderation, audit retention, per-user quotas, deletion/retention APIs, signed object storage, durable job queue, backups, rate limiting and security review. Local model and render calls are synchronous bounded operations; reverse proxy timeouts must match them. No claim of load testing or compliance certification.

## Sources for integration contracts

- https://developers.facebook.com/docs/graph-api/reference/page/video_reels/
- https://developers.facebook.com/docs/graph-api/reference/shadow-ig-user/media/
- https://developers.facebook.com/docs/graph-api/reference/shadow-ig-user/media_publish/
- https://github.com/meta/agentic-tools (developer platform MCP, separate from Edits)
- https://www.theverge.com/tech/1027444/instagram-edits-desktop-ai-agents-muse-mcp (Edits desktop MCP announcement coverage)

Verify the selected Graph API version, account type, permission requirements, upload format and status contract in current official documentation before enabling live publishing.
