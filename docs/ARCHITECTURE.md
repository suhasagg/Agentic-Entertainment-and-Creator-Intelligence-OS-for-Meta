# Architecture deep dive

## Scope

This project implements creative orchestration, private collaboration, durable application state, optional paid media generation, local media assembly and permission-controlled distribution. The Meta integrations are independent external adapter implementations, not internal Meta architecture. The diagrams distinguish implemented paths from proposed native extensions.

![Platform](graphics/01-platform.svg)

## Control-plane sequence

1. FastAPI resolves a configured bearer identity; the project owner or member role determines operations. A creative brief contains one of five experience IDs, title, premise, genre, era, cast, preferences, continuity, rights attestations and optional opaque asset IDs.
2. Project creation validates rights and asset ownership before planning. Revision loads the previous scoped memory and uses optimistic revision comparison when committing results. A model request is not held under the project database transaction.
3. The master graph uses Command routing. Each domain calls a separately compiled graph; the child dispatches Send tasks containing a role ID and scoped state. The role registry determines its mission and only read-only tool. All workers use an explicit result-list reducer; the join executes after the worker superstep.
4. Each specialist may make an independent model request with a single allowed function; if called, the tool arguments must be an empty object and the return is read from state. The final answer is validated as SpecialistOutput. Local guidance is a labeled fallback. Director synthesis is one separate model request producing Plan.
5. The evaluation child graph dispatches four independent evaluators. Structural checks are deterministic. Low model scores or flagged safety issues generate repair feedback. The repair node selects relevant specialists by feedback categories, merges new role outputs and returns to the supervisor using Command. At most two repairs are permitted; unresolved issues reject the plan.
6. The current revision and memory records are stored atomically. Actual media generation and publishing are not permitted by creative model tool schemas. The owner can request optional paid generation, local render, review and external publication separately.

![Master graph](graphics/02-agent-runtime.svg)

## Domain role architecture

### Personalized AI Cinema

![Personalized AI Cinema](graphics/03-personalized-cinema.svg)

Original cast, preferences and private visual references. The five role contracts are Personal Story (brief), Casting (rights), Personalization (preferences), World Builder (memory), Cinematography (format). This graph returns five structured contributions on initial execution; a repair may selectively refresh them. The common director and evaluation stages are shared across domains.

### Autonomous AI Film Studio

![Autonomous AI Film Studio](graphics/04-film-studio.svg)

Screenplay to shot plan, media jobs and local edit. The five role contracts are Screenwriter (brief), Production Designer (memory), Film Camera (format), Sound Designer (rights), Editor (format). This graph returns five structured contributions on initial execution; a repair may selectively refresh them. The common director and evaluation stages are shared across domains.

### Social AI Cinema

![Social AI Cinema](graphics/05-social-cinema.svg)

Collaboration, voting, private premiere and review. The five role contracts are Ensemble Writer (brief), Collaboration (rights), Branching Story (memory), Premiere (format), Community Safety (rights). This graph returns five structured contributions on initial execution; a repair may selectively refresh them. The common director and evaluation stages are shared across domains.

### Agentic Reels Universe

![Agentic Reels Universe](graphics/06-reels-universe.svg)

Vertical episodes, continuity, publishing and insights. The five role contracts are Hook (format), Episode Writer (brief), Continuity (memory), Vertical Editor (format), Creator Strategy (preferences). This graph returns five structured contributions on initial execution; a repair may selectively refresh them. The common director and evaluation stages are shared across domains.

### Nostalgia Cinema

![Nostalgia Cinema](graphics/07-nostalgia.svg)

User-supplied memories, era-inspired original stories. The five role contracts are Memory Curator (memory), Era Research (brief), Nostalgia Story (preferences), Archive Rights (rights), Restoration Editor (format). This graph returns five structured contributions on initial execution; a repair may selectively refresh them. The common director and evaluation stages are shared across domains.

## Model contracts and tool isolation

![Tool calling](graphics/14-agent-tools.svg)

A role's input context is minimized to its declared tool. It may request the same tool once using the OpenAI-compatible function call shape. No caller-controlled tool URLs, model versions or credentials are accepted. The director gets all scoped specialist results and the creative text, not private image bytes. Model output is validated and remains untrusted text. No tool can mutate project state or trigger an external action. Tool call traces record actual calls rather than inferred usage. Fallback results remain labeled; evaluation failures produce null scores.

![Quality and repair](graphics/15-evaluation-replanning.svg)

The threshold is 75. Four model assessments are advisory and structural checks are deterministic. This is not a calibrated benchmark or content moderation certification. The safety evaluator may flag issues and trigger repair, but rights attestations and mandatory human approval remain the primary release gate. Failed or unavailable model evaluation is visible and must not be treated as a safety pass. The graph has a recursion limit, at most two repairs and bounded model request counts.

## Persistence and concurrency

![Memory](graphics/10-memory-social-data.svg)

The app uses SQLite WAL by default, optionally PostgreSQL through a fixed SQL compatibility wrapper. PostgreSQL transactions serialize writes using a fixed advisory transaction lock, mirroring BEGIN IMMEDIATE for correctness; queries remain parameterized. Separate read requests are scoped to a project. The six memory layers are relational revision records. The previous semantic, personalization and reflective records are serialized to a bounded string for the next creative run. No semantic-vector index or model training is implied.

Project members may view, comment and vote; owners control invitations, revisions, render, memory inspection, jobs and publishing. Vote uniqueness is project/user/revision. Host playback uses timestamp and playing state; participants manually synchronize. The private shared filesystem stores normalized uploads and generated files. For multi-node use replace it with authenticated object storage and improve lock granularity; retention and account deletion are separate deployment work.

## Approval, durable effects and recovery

![Approval](graphics/12-checkpoint-review.svg)

The approval graph uses a persistent SQLite or PostgreSQL saver. The thread ID is review:project:revision and the state contains the render filename. A native interrupt creates the waiting state. The owner confirms rights and distribution through a revision-checked API, which resumes with Command. The app only persists approval after the checkpoint returns approval. The checkpoint database is separate from application memory; it does not checkpoint the entire creative planning graph. An already completed checkpoint can be reread if an application commit failed.

![Execution services](graphics/16-execution-agents.svg)

![Media](graphics/13-media-jobs.svg)

The SQL job ledger stores an idempotency key (project, revision, kind, scene). Render/assembly uses a normalized scene key. Redis RQ queues a stable job ID. Workers claim only queued or dispatch-unknown states under a transaction and verify revision before execution; revision is checked again before artifact attachment. Paid POST calls are never automatically retried. Provider prediction IDs are recorded and output polling is read-only. A crash before persisting the prediction ID is ambiguous; operator reconciliation is necessary. A stale generation can still incur provider cost if the revision changes during execution. Rendering and assembly are local and bounded; existing renders are immutable within a revision.

## Meta distribution and privacy

![Distribution](graphics/09-meta-publishing.svg)

The publishing adapter requires an approved current revision, designated operator, configured account token, explicit live flag and reachable HTTPS export origin. Instagram uses container creation, status polling and media_publish; Facebook uses start, hosted upload and finish. The upload host is constrained and tokens are never forwarded to arbitrary URLs. Expiring export tokens are bearer links; restrict logging and avoid sharing them outside the authorized flow. A remote mutation failure may be ambiguous; retain recorded IDs and inspect the account rather than resending.

The optional insights endpoint returns configured provider metrics of a successfully published current revision. The deterministic CreatorIntelligenceAgent calculates engagement and watch metrics from manually entered aggregates; it does not automatically convert raw Meta metrics or infer audience traits. The Edits integration is an operator CLI bridge that discovers actual local MCP tool schemas and requires an explicit allowlist and confirmation; it is not an in-app verified Edits workflow.

![Governance](graphics/08-governance.svg)

## Deployment and nonfunctional tradeoffs

![Deployment](graphics/11-deployment.svg)

The Compose reference provides PostgreSQL, Redis AOF, API, worker and private filesystem storage. API planning remains synchronous and may require long request timeouts with configured LLMs. Production hardening needs durable asynchronous planning, job reconciliation and outbox, provider time/cost budgets, OIDC/tenant isolation, rate limits, moderation and verifiable rights, retention/deletion and audit policy, telemetry and alerting, encrypted backups, secrets rotation, signed object storage and capacity/load/security tests. Global advisory lock serializes app writes, so performance is intentionally conservative. No numerical SLA or capacity is claimed.

## Provider contracts

- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- Replicate predictions: https://replicate.com/docs/topics/predictions/create-a-prediction
- RQ jobs: https://python-rq.org/docs/jobs/
- Facebook Page Reels: https://developers.facebook.com/docs/graph-api/reference/page/video_reels/
- Instagram media: https://developers.facebook.com/docs/graph-api/reference/shadow-ig-user/media/
- Instagram media publish: https://developers.facebook.com/docs/graph-api/reference/shadow-ig-user/media_publish/

Check selected model input schema, current API version, account permissions, AI labeling, publishing format and terms in the actual configured environment before enabling live operations.

## Native Muse integration extension

See [Meta Muse, Meta AI and Vibes](META_MUSE.md) for the implemented role router, image jobs, ASR, SAM, OAuth MCP and manual Vibes handoff. The native product-access boundaries remain explicit.

![Model routing](graphics/17-muse-routing.svg)
