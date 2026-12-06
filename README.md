# Agentic Entertainment and Creator Intelligence OS for Meta

**Independent engineering project · Hierarchical LangGraph · Five entertainment domains · 25 creative specialists · Four evaluator agents · Six persistent memory layers · Governed media production**

An agentic creative operating system inspired by CineVerse, designed around the Meta creator ecosystem. It transforms user-supplied original or licensed story concepts into cinematic plans, optional generated media, collaborative private premieres and review-controlled social distribution.

This is a production-oriented private-pilot reference implementation, not an official Meta product, a partnership, or a certified public production deployment. The code implements concrete orchestration and external adapter contracts; real paid providers and Meta endpoints require account credentials, schema validation and live acceptance tests.

![System architecture](docs/graphics/01-platform.svg)

## Contents

- [Five entertainment domains](#five-entertainment-domains)
- [Hierarchical agent architecture](#hierarchical-agent-architecture)
- [Tool calling and evaluation](#tool-calling-and-evaluation)
- [Persistent memory](#persistent-memory)
- [Production and editing](#production-and-editing)
- [Human approval](#human-approval)
- [Meta integration](#meta-integration)
- [System design and reliability](#system-design-and-reliability)
- [Run locally](#run-locally)
- [Code map](#code-map)
- [Verification and limitations](#verification-and-limitations)

## Five entertainment domains

Each domain has a separately compiled LangGraph child graph and five registered specialist roles. Only the selected experience executes in one planning run. A configured compatible LLM makes a separate request for each specialist and evaluator; offline mode uses deterministic guidance and does not pretend to have performed independent AI reasoning.

### Personalized AI Cinema

![Personalized AI Cinema](docs/graphics/03-personalized-cinema.svg)

| Specialist | Responsibility | Scoped tool |
|---|---|---|
| Personal Story | Original emotional arc | `brief` |
| Casting | Consenting fictional roles | `rights` |
| Personalization | Explicit preferences | `preferences` |
| World Builder | Setting and rules | `memory` |
| Cinematography | Framing and rhythm | `format` |

### Autonomous AI Film Studio

![Autonomous AI Film Studio](docs/graphics/04-film-studio.svg)

| Specialist | Responsibility | Scoped tool |
|---|---|---|
| Screenwriter | Scene transitions | `brief` |
| Production Designer | Props and locations | `memory` |
| Film Camera | Coverage and lighting | `format` |
| Sound Designer | Score and narration cues | `rights` |
| Editor | Pacing and captions | `format` |

### Social AI Cinema

![Social AI Cinema](docs/graphics/05-social-cinema.svg)

| Specialist | Responsibility | Scoped tool |
|---|---|---|
| Ensemble Writer | Balanced participant roles | `brief` |
| Collaboration | Shared decisions | `rights` |
| Branching Story | Alternate endings | `memory` |
| Premiere | Private screening plan | `format` |
| Community Safety | Consent and privacy risks | `rights` |

### Agentic Reels Universe

![Agentic Reels Universe](docs/graphics/06-reels-universe.svg)

| Specialist | Responsibility | Scoped tool |
|---|---|---|
| Hook | Opening seconds | `format` |
| Episode Writer | Serialized story beats | `brief` |
| Continuity | Persistent character rules | `memory` |
| Vertical Editor | Portrait composition | `format` |
| Creator Strategy | Creative experiments | `preferences` |

### Nostalgia Cinema

![Nostalgia Cinema](docs/graphics/07-nostalgia.svg)

| Specialist | Responsibility | Scoped tool |
|---|---|---|
| Memory Curator | Separate fact from fiction | `memory` |
| Era Research | Era-inspired design | `brief` |
| Nostalgia Story | Reflective narrative | `preferences` |
| Archive Rights | Flag permission issues | `rights` |
| Restoration Editor | Non-destructive montage | `format` |

The web app supports the five modes, typed briefs, private image uploads, plan and trace inspection, revisions, project invitations, ending votes, comments, host-controlled playback, metrics and media job submission. The experience layer is independent of the distribution platform. Nostalgia uses explicitly supplied memories, not access to private Facebook history. Social cinema collaboration occurs in the workspace, not inside Messenger.

## Hierarchical agent architecture

![Master graph](docs/graphics/02-agent-runtime.svg)

The master supervisor validates the experience and returns a native LangGraph `Command(goto=...)` to the selected domain node. The node invokes that domain's independently compiled child graph. The child graph dynamically constructs `Send("worker", state)` tasks, one per selected role; each worker receives its own scoped input. A list reducer accumulates results from the same superstep and the join runs before returning to the parent. The parent merges results by role so targeted repairs replace the relevant prior output rather than duplicating it.

The director is a separate model synthesis stage. It receives the structured specialist recommendations, brief, selected domain, bounded memory and previous repair feedback. Its output is validated against a typed Plan (logline, world bible, 2–8 scenes with action/camera/audio/duration, caption, alternative endings and continuity notes). Each scene has duration bounds. The plan is not a claim that media has already been generated.

| State concept | Implementation |
|---|---|
| Parent state | Brief, memory, direction, craft results, plan, issues, assessments, repair count, selected roles, trace, provider |
| Child state | Scoped role task, input brief, memory, optional plan, result list reducer |
| Dynamic routing | Supervisor Command to one domain; repair Command back to supervisor |
| Parallel execution | Send per specialist, five maximum concurrent creative branches |
| Fan-in | Child join after worker superstep; director waits for domain result |
| Evaluation | Separate compiled child graph with four parallel assessment workers |
| Replanning | Feedback selects memory, rights or format roles; empty selection reruns all |
| Termination | At most two repair iterations; unresolved issues reject the plan |

### Execution agents

In addition to the 25 creative and four evaluator roles, the master supervisor, director, repair stage and four typed execution services have separate responsibilities. The execution services are deterministic, not autonomous LLM agents.

![Execution agents](docs/graphics/16-execution-agents.svg)

| Component | Responsibility | Boundary |
|---|---|---|
| Supervisor | Select domain and route repair | No external mutations |
| Director | Synthesize typed scene plan | Model output is data |
| Repair | Select roles to revisit | Maximum two attempts |
| GovernanceAgent | Check explicit rights attestations | Not proof of licensing or comprehensive moderation |
| RenderAgent | Storyboard render or generated-media assembly | Local FFmpeg |
| DistributionAgent | Invoke configured Meta publishing adapter | Owner approval and publisher identity required |
| CreatorIntelligenceAgent | Aggregate engagement analysis | No private targeting inference |

## Tool calling and evaluation

![Tool contract](docs/graphics/14-agent-tools.svg)

A role advertises only one read-only context function (`brief`, `rights`, `preferences`, `memory`, or `format`). The model can request at most one tool invocation; its exact name and empty argument object are validated. Results come from the current project state, not caller-supplied IDs. The final model response must match the typed schema. Malformed output or provider failure returns labeled local guidance. Neither specialists nor evaluators can invoke shell commands, arbitrary network URLs, publish APIs or paid media generation.

![Evaluation and replanning](docs/graphics/15-evaluation-replanning.svg)

| Evaluator | What it examines | Behavior |
|---|---|---|
| Semantic | Narrative coherence and premise | Independent model assessment |
| Cinematic | Shot progression and pacing | Independent model assessment |
| Continuity | Character, setting, timeline and memory | Independent model assessment |
| Safety | Consent, copyright and disclosure risks | Advisory model assessment, not legal proof |
| Structural validation | Scene count, distinct titles, Reels duration | Deterministic |

Model scores below 75, or reported safety issues, trigger targeted rework. The supervisor reruns selected roles and the director synthesizes again. After two repairs, unresolved issues cause rejection. If an evaluator cannot run, its score is null, not fabricated; human review remains mandatory. A worst-case three-pass plan can use up to 57 model requests (each of nine tool-enabled roles up to two requests plus one director request per pass); deployment quotas and provider budgets must be set before public access.

## Persistent memory

![Six memory layers](docs/graphics/10-memory-social-data.svg)

| Layer | Stored content | Use |
|---|---|---|
| Working | Current title, mode, scene count | Track current production |
| Episodic | Logline, trace, provider | Inspect previous creative runs |
| Semantic | World bible and continuity | Preserve fictional world rules |
| Procedural | Approval policy and repair cap | Record workflow contracts |
| Personalization | Explicit genre, era and preferences | User-directed creative context |
| Reflective | Evaluator findings and repair count | Guide revisions |

Memory records are keyed by project, layer and revision and written in the same transaction as project updates. The latest semantic, personalization and reflective entries supply a bounded text context to the next revision. Older records beyond the retention window are removed from this table; this is not complete user-data deletion. It is relational memory, not a vector database or autonomous retrieval system. The separate LangGraph checkpoint store tracks the human review graph, not these six memory layers.

## Production and editing

![Media jobs](docs/graphics/13-media-jobs.svg)

The application can run without external credentials using local Pillow/FFmpeg storyboard rendering, with private authorized stills. For real generated media, configure the Replicate adapter with pinned image, video, voice and music model versions and operator-verified input contracts. Each per-scene generation job requires explicit user confirmation and is disabled by default. The worker records a durable intent, submits one provider prediction, saves its ID and polls for completion. Output downloads are restricted to provider delivery hosts and bounded in size. Files are normalized locally, stored privately and accessible only to the project owner.

| Mode | Actual output |
|---|---|
| Image | Normalized PNG from a configured model |
| Video | Normalized silent H.264 MP4 clip, bounded duration |
| Voice | MP3 original narration from configured voice model |
| Music | MP3 score from configured music model |
| Render | Local storyboard MP4 |
| Assemble | Generated clip or still per scene, optional narration/music mix, H.264/AAC MP4 |

Assembly chooses a generated video or image when present, otherwise an authorized still or local title card. It normalizes geometry and timing, loops video if needed, pads or mixes audio and concatenates the scene clips. For Reels it uses 720×1280; other modes use 1280×720. Generate media and queue assembly before creating a render for that revision. Existing renders are not silently overwritten. There is no automatic actor cloning, face replacement, licensed celebrity marketplace or guaranteed cinematic fidelity.

## Human approval

![Checkpoint review](docs/graphics/12-checkpoint-review.svg)

The review graph is a separate, persisted native LangGraph workflow. `POST /review` prepares a thread scoped to project and revision. The graph calls `interrupt()` with the render identifier and review requirements. The owner reviews the actual MP4 and explicitly confirms rights and distribution. `POST /approve` verifies the current revision and resumes via `Command(resume=...)`. A completed checkpoint can be reread if the application transaction needs recovery. Approval is persisted on the current revision; a new revision clears the render, approval and export links. Publishing is always a separate confirmed action.

## Native Meta Muse integration (December 2026)

![Muse model routing](docs/graphics/17-muse-routing.svg)

The optional hosted Muse provider routes director and remix synthesis to **Muse Wonder 1.0**, narrative-heavy specialists and all four evaluators to **Muse Spark 1.3**, and repeatable specialist tasks to **Muse Ember 1.0** (released November 9, 2026). The deterministic supervisor still selects the user-requested domain. The model client uses the official Model API endpoint, scoped tools, role-specific reasoning effort, typed validation and actual model provenance.

![Muse media](docs/graphics/18-muse-media.svg)

Muse Image 1.0 generates private scene images through the durable job queue. Muse Voice Transcribe 1.0 produces turn-timed captions from a current render's audio. SAM 3.1 returns segmentation geometry for an authorized project image. All media features require explicit opt-in and owner confirmation. Existing video, speech synthesis and music generation continue through the separate provider adapters.

![Meta connector](docs/graphics/19-meta-ai-connector.svg)

An MCP Streamable HTTP connector candidate exposes scoped project, production, analytics and creative-space summaries, plus a draft-only brief tool. It uses an external OAuth authorization server and explicit account mapping. It has not been registered or approved by Meta. No tool can publish, spend, approve or attest rights.

![Vibes workflow](docs/graphics/20-vibes-workflow.svg)

Vibes support is a continuity-aware remix draft and approved video/metadata handoff, not native API posting. The user must import manually if supported. Muse Spaces-inspired workspace summaries are available through MCP; native Spaces and private Active Memory/Focus access are not claimed.

![Muse workspace](docs/graphics/21-muse-spaces-memory.svg)

Configure `LLM_PROVIDER=muse` and `MODEL_API_KEY`; keep `MUSE_MEDIA_LIVE=0` until provider permission and cost are verified. Wonder Full is Muse Code-only, not a Model API target. Spark Open and Glimmer need separately hosted inference. See [full Meta Muse integration guide](docs/META_MUSE.md) for sources, model contracts, setup, security and access limitations.

## Meta integration

![Meta publishing](docs/graphics/09-meta-publishing.svg)

| Surface | Implemented integration | Required validation |
|---|---|---|
| Facebook Page Reels | Start / hosted upload / finish | Page account, token, scopes, API version, format tests |
| Instagram Reels | Create media container, poll, publish | Linked professional account, permissions, live tests |
| Meta creator insights | Read endpoint for configured metrics of published media | Account-specific metric names and scopes |
| Edits | Generic local stdio MCP tool discovery and allowlisted confirmed invocation | Actual installed Edits server schema |
| Meta AI / Muse | OAuth MCP connector candidate and hosted Muse Model API adapters | Connector approval and live tests |
| Vibes | Approved manual video / caption / remix handoff | Native import/posting API not verified |
| Messenger / WhatsApp / Horizon | Conceptual extensions only | Platform-specific APIs and review |

Meta tokens are server configured; a single designated publisher may invoke live publishing. The app uses expiring HTTPS media export links, stores publish intent and remote IDs, and refuses to automatically retry ambiguous external mutations. Native hosted Muse model adapters are implemented separately. Meta AI connector registration, Vibes native posting, Messenger and Horizon integrations are not claimed. Meta-specific AI disclosures must be configured and reviewed before publishing.

## System design and reliability

![Governance](docs/graphics/08-governance.svg)

The API enforces owner versus member permissions. The model only receives scoped textual inputs; paid media and publishing are never direct model tools. SQLite WAL is the default local datastore. PostgreSQL can store application records using fixed parameterized SQL and a global advisory transaction lock, while a separate LangGraph PostgreSQL checkpointer persists approval state. Redis AOF + RQ provide durable queue delivery for media and render workers. SQL is the authoritative job ledger; duplicate submissions reuse the existing row. A stale revision does not attach artifacts to a newer project.

![Deployment](docs/graphics/11-deployment.svg)

The durable stack is a private single-host reference. App media uses a shared filesystem volume rather than distributed object storage. Planning and live publishing remain synchronous; render and paid media jobs can use workers. A crash between SQL intent and Redis enqueue can leave a queued or dispatch-unknown row, and a crash during provider submission can leave a running job. There is no automatic recovery of ambiguous paid effects: an operator must reconcile the job and provider IDs. This favors duplicate prevention over at-least-once execution. PostgreSQL write serialization favors correctness over high throughput and must be refined for large-scale multi-tenant deployment.

## Run locally

```bash
cp .env.example .env
# Set distinct random CREATOR_KEYS; keep MEDIA_LIVE=0 and META_LIVE_PUBLISH=0.
docker compose up --build
```

Open http://127.0.0.1:8000. Generate a plan, render a preview, invite a collaborator, review the result. The OpenAPI documentation is at /docs. With no model credentials, the UI labels local fallback and unavailable model assessments.

### Durable stack

```bash
# Set a URL-safe random POSTGRES_PASSWORD in .env.
docker compose --env-file .env -f compose.production.yaml up --build
```

This starts PostgreSQL, Redis, checkpoint migration, API and worker services. Keep all external live flags disabled until verified. Configure pinned Replicate models if media generation is needed. See [runbook](docs/RUNBOOK.md) for the complete workflow, configuration and operational gates.

## Code map

| Source | Purpose |
|---|---|
| [creator/runtime.py](creator/runtime.py) | Master Command routing, synthesis, evaluation, repair |
| [creator/agents/registry.py](creator/agents/registry.py) | 25 creative roles and 4 evaluator contracts |
| [creator/agents/domains.py](creator/agents/domains.py) | Five compiled domain graphs, evaluation graph, Send and reducer join |
| [creator/agents/model.py](creator/agents/model.py) | Independent model requests, bounded tool calls and validation |
| [creator/agents/tools.py](creator/agents/tools.py) | Scoped context functions |
| [creator/memory.py](creator/memory.py) | Six persistent memory layers |
| [creator/checkpoints.py](creator/checkpoints.py) | Native interrupt/resume; SQLite and PostgreSQL checkpointing |
| [creator/store.py](creator/store.py) | Application persistence, ACL and audit |
| [creator/jobs.py](creator/jobs.py) | Durable job ledger and Redis RQ dispatch |
| [creator/media.py](creator/media.py) | Pinned external generation adapter and artifact normalization |
| [creator/assembly.py](creator/assembly.py) | Multi-scene media and audio assembly |
| [creator/execution.py](creator/execution.py) | Deterministic render, distribution, governance and intelligence agents |
| [creator/meta.py](creator/meta.py) | Meta Reels publishing and insights |
| [creator/muse.py](creator/muse.py) | Native Muse routing, image, ASR and SAM |
| [creator/meta_connector.py](creator/meta_connector.py) | OAuth-protected MCP candidate |
| [creator/remix.py](creator/remix.py) | Remix / episode draft and Vibes handoff |
| [creator/edits.py](creator/edits.py) | Explicit MCP operator bridge |
| [creator/api.py](creator/api.py) | Project, media, social, memory, jobs, review, analytics and publishing endpoints |
| [web/](web/) | Responsive creator interface |
| [tests/](tests/) | Offline graph, access, memory, approval, queue and mock tool-call tests |
| [compose.production.yaml](compose.production.yaml) | PostgreSQL, Redis, API and worker deployment |

## Verification and limitations

Tests cover all five domains and scene counts, specialist tool calling with a mocked model, targeted replanning, project authorization, collaboration, memory records, checkpoint review, job idempotency and metrics. CI is configured for SQLite and PostgreSQL plus source compilation, SVG XML parsing and JavaScript syntax. Presence of tests is not proof that they passed; check [Actions](https://github.com/suhasagg/Agentic-Entertainment-and-Creator-Intelligence-OS-for-Meta/actions).

Live provider models, real Meta publishing, actual Edits tools, load testing, full privacy deletion, object storage, OIDC, moderation, comprehensive cost controls, automated recovery and security certification are not verified or not implemented. Do not expose the private pilot publicly without these controls. Only original or licensed materials and consenting likenesses are allowed. This repository is independent and is not affiliated with or endorsed by Meta.

See [architecture deep dive](docs/ARCHITECTURE.md), [runbook](docs/RUNBOOK.md), and [source map](docs/SOURCE_MAP.md).

## Commercial, studio and celebrity video intelligence — system design

**Focus:** Social AI cinema, Reels and creator monetization.

The existing five LangGraph domain graphs, 25 specialist roles, four evaluator roles, six persistent memory layers, consent gates, native review checkpoint, media generation adapters and Meta Reels publishing/insights adapters remain the creative foundation. The CreatorIntelligenceAgent computes aggregate engagement and watch duration from manual metrics. Authorized creator/meta.py insights and Muse transcription may provide reviewed inputs to the independent analytics ledger. Existing Meta publishing does not automatically enforce the commercial manifest or native synthetic label; use separate review and native platform checks.

![Repository-specific rights and production workflow](docs/graphics/readme-rights-workflow.svg)

### Rights-cleared actor and creator commerce

See [Commercial Creator Studio](docs/COMMERCIAL_STUDIO.md) and [implementation](commerce.py).

| Component | Implemented workflow |
|---|---|
| Digital actor catalogue | Operator records fictional actors or licensed performers. Fictional actors must not imitate a real person. |
| Celebrity likeness and consent | Independent operator-reviewed contract evidence hash, creator/performer scope, commercial AI video and advertising terms, allowed platforms, dates and revocation. |
| Licensing marketplace | Private catalogue of available active grants; no licence sale, signature verification or payment transaction. |
| Rights and originality gate | Review all cast and media, exact rendered file hash, destination/channel, title, description, rights and eligibility evidence. Token overlap and duplicate video hashes are screening proxies, not copyright proof. |
| Synthetic content disclosure | Explicit synthetic-media declaration, descriptive notice, YouTube containsSyntheticMedia and made-for-kids choices. Native Meta labels require separate verification. |
| Publishing | Authorized public YouTube OAuth upload with channel check, explicit confirmation, fresh licence check and ambiguous-attempt hold. Facebook/Instagram handoff is manual in the commercial module. |
| Advertising eligibility | Operator-reviewed evidence of channel/content eligibility; monetization approval remains a platform decision. |
| Creator revenue | Import verified final net receipts for the correct publication and channel; reject overlapping periods; keep estimates separate. |
| Royalty accounting | Integer minor-unit allocations by contractual basis points; creator receives rounding residual. No money transfer. |
| Settlement | Verify external payment and reconcile exact allocations; no automated payout. |
| Rights knowledge graph | Actor, grant, release, publication, receipt, revocation and settlement relationships. |
| Revenue dashboard | Private HTML ledger by currency, role, payee and settlement state. |

The local database is trusted-operator storage. A signed document hash is not proof of authenticity or legal rights. Use only original or properly licensed assets; no deceptive endorsements. Revocation blocks subsequent release actions, but existing external posts require separate removal. Platform approval, regulatory compliance, tax, refund, dispute and payment infrastructure are external requirements.

### Video intelligence and celebrity creative analytics

![Video intelligence feedback architecture](docs/graphics/video-intelligence.svg)

See [baseline implementation](video_intelligence.py), [video intelligence architecture](docs/VIDEO_INTELLIGENCE.md), [advanced implementation](video_intelligence_advanced.py) and [advanced runbook](docs/ADVANCED_VIDEO_INTELLIGENCE.md).

![Revision-bound video intelligence workflow](docs/graphics/readme-intelligence-workflow.svg)

The modules operate on an explicitly authorized performer/creator/project/revision and exact local video hash. They use a private SQLite evidence ledger. Imported reports are tied to platform, channel, remote video ID, date window and evidence hash. Report periods cannot overlap for the same remote video; a remote ID cannot be attached to a different video revision. The operator must validate report semantics, permissions and source authenticity.

#### Video, scene and audience intelligence

| Capability | Implementation and interpretation |
|---|---|
| Video understanding | FFprobe stream, duration and resolution metadata; FFmpeg sampled grayscale frames; optional configured vision model analyzes up to ten scenes, three sampled frames per scene. This is not continuous video/audio understanding. |
| Scene segmentation | Operator-provided contiguous timestamp manifest plus sampled hard-cut candidates. Not exact automated shot boundary detection. |
| Cinematic quality | Dark/bright frame fractions, frame differences, sampled audio levels and missing-audio checks. Annotated continuity, visual artifact and sound findings are reviewed by a human. |
| Audience retention | Timestamp samples mapped to scene starts/ends with bounded tolerance. Large observed drop-offs produce draft recommendations; not causal attribution or unique-viewer survival. Repeated viewing can exceed 100%. |
| Engagement and watch duration | Actions per view and average watch seconds; completion rate only if supplied with compatible definition. No invented or cross-platform-equivalent metrics. |
| Audience sentiment | Aggregate English lexical positive/negative/unknown proxy; raw feedback is not persisted. No validated multilingual or emotion model. |
| Celebrity brand intelligence | Authorized performer ID, genre and scene tags plus reviewed brand safety annotations. No biometric recognition, sensitive inference or automatic reputation scoring. |
| Narrative intelligence | Scene-tagged outcomes, dialogue/action/hook/ending comparisons and evidence-backed edit suggestions. |
| Trailer, product placement and sport | Tagged scene and review evidence for editorial assessment; no automatic sports action recognition, ad conversion attribution or endorsement verification. |
| Multilingual and digital-actor quality | Reviewed subtitle, dubbing and consistency notes. No automatic translation, likeness matching or audio semantic quality model. |
| Safety and copyright | Reviewed human/model annotations; a hold blocks draft refinement. No automatic copyright matching or safety certification. |
| Commercial performance | Imported revenue, per-thousand-view rate and creator dashboard. Use the separate commercial ledger for finalized payable receipts where installed. |
| Historical trends | Descriptive completion baselines across at least five distinct videos. Not an expected future revenue estimate. |

#### Semantic creative memory and retrieval

The lexical graph links performer, franchise, genre, scenes and metric IDs. The advanced layer sends explicitly approved sampled frames to a configured vision endpoint; structured observations remain unreviewed until operator approval. Reviewed scene descriptions are embedded using a configured embedding API. Normalized cosine search retrieves up to ten distinct scene hits with their report IDs and contextual evidence. This is actual dense-vector retrieval plus evidence links, not a distributed GraphRAG database, automatic LLM legal reasoning or fully autonomous creative learning.

#### Predictive intelligence

The training path estimates the probability of reaching a specified views threshold within a fixed 1–90 day horizon, using only pre-release metadata features (duration, scene count, exposure, cut candidates and audio presence). It requires at least 100 distinct videos with authorized reports covering a consistent horizon; the chronological 60/20/20 train, calibration and test split must contain both target classes. A regularized logistic model is calibrated on the middle split and evaluated on held-out Brier score and reliability bins against a training-prevalence baseline. Inference is held when the candidate does not beat that baseline. No trained celebrity model, demonstrated commercial accuracy, prospective validation, causal predictor or revenue forecast is supplied.

#### Creative refinement and experimentation

1. Register a rights-cleared rendered version and import authorized metrics.
2. Examine scene-level retention, aggregate feedback, quality checks and reviewed safety annotations.
3. Approve a draft direction and preserve a hash of the evidence report.
4. Explicitly authorize a new FFmpeg clip variant; recheck the input hash and rights, block unresolved holds, write a new private MP4 without overwriting the source.
5. Register the revised video as a distinct revision. New generated scenes can be produced separately using existing authorized creative workflows; the intelligence module does not automatically invoke generation providers.
6. Run a private controlled experiment with consented participants, stable pseudonymous randomized assignment, participant cap and one verified binary completion outcome per assignment. Delivery of the assigned video is manual.
7. Compare completion differences and an approximate unadjusted 95% interval only when sample/completeness checks pass. No automatic rollout or claims of causal improvement from observational data.
8. Review and approve the next brief, then repeat with new measured outcomes.

The refinement path edits actual video bytes for a trimmed variant. It does not generate replacement scenes, rewrite models, autonomously optimize the runtime or publish externally.

#### Platform reporting and portal

- YouTube Analytics adapter: desktop OAuth read-only scope, raw aggregate and retention reports for an authorized video. Operator maps response columns and converts units; live channel access required.
- Meta Graph adapter: configured Graph API version, authorized token, verified media ID and metric field list; raw response requires explicit normalization. No native Meta A/B traffic control.
- Studio reporting: authorized aggregate import only; no Netflix private audience data or streaming telemetry connection.
- Read-only authenticated local portal: loopback-bound HTTP, token-to-creator mapping, HTML dashboard and JSON report endpoints; ownership checks and no state-changing routes. No public multi-tenant celebrity SaaS, browser login or production identity service.

### System design and data boundaries

| Layer | Responsibility |
|---|---|
| Existing creative studio | Planning, specialist agents, media generation adapters, assembly, existing approvals and manual handoff. |
| Rights/consent boundary | Verify permission and provenance outside the app; scope actor, asset, project, revision and external processing. |
| Evidence storage | SQLite transactions and immutable IDs for registered videos, reports, annotations, semantic observations, embeddings, models, edits, trials, assignments and outcomes. |
| Media inspection | Bounded local FFprobe/FFmpeg operations, optional external vision/embedding calls with explicit consent. Untrusted media requires sandboxing. |
| Analysis | Deterministic statistics, reviewed annotation holds, graph retrieval and descriptive/predictive evaluation. |
| Human-controlled actions | Review model observations, explicitly authorize private edits and experiments, independently approve distribution. |
| Presentation | JSON reports, private HTML summaries, read-only local portal and linked architecture gallery. |

### Run and validate

From the repository root, use Python 3.10+ for these independent modules (the existing creative runtime may require a newer Python version), FFmpeg and FFprobe for local media analysis. Keep the ledger, tokens, client secrets, real videos and private data outside the checkout.

```sh
python video_intelligence.py --help
python video_intelligence_advanced.py --help
python video_intelligence.py --db /private/creative.db report --video VIDEO_ID --metric REPORT_ID
python video_intelligence.py --db /private/creative.db dashboard-html --creator CREATOR_ID > /private/dashboard.html
python video_intelligence_advanced.py --db /private/creative.db serve --port 8787
python -m unittest discover -s tests -p 'test_video_intelligence*.py'
```

For the portal configure VIDEO_PORTAL_TOKENS as a map of strong tokens to creator IDs. Configure VIDEO_OPENAI_API_KEY, VIDEO_VISION_MODEL and VIDEO_EMBED_MODEL only after confirming external processing permission and provider access; configure VIDEO_META_TOKEN and VIDEO_META_GRAPH_VERSION for authorized Meta reporting. Complete JSON fixture schemas, example commands, scope, limitations and review steps are in the linked runbooks and tests.

### Verification and production readiness

The committed baseline and advanced modules include regression tests for retention, feedback, duplicate periods, rights holds, experiment comparison, ownership scope, private trial assignment, model fitting and semantic evidence search. These use synthetic data and mocked media/provider paths where applicable. A committed test is not proof of a passing test run. Check GitHub Actions and run local tests before relying on the implementation.

**Still required:** full video/audio semantic models, automatic rights-reviewed replacement-scene generation, native platform A/B traffic allocation, validated production forecasting, live provider acceptance tests, signed rights verification and revocation/deletion workflows, secure production identity and tenant isolation, media sandboxing, scaling and privacy controls. No independent production certification, actual celebrity agreement, direct Netflix integration, guaranteed monetization or automated payment is claimed.

For the rights and revenue workflow run `python commerce.py --help`; test with `python -m unittest discover -s tests -p test_commerce.py`.


## Copyright and Monetization Compliance Engine

![Copyright and monetization compliance control plane](docs/graphics/compliance-workflow.svg)

[Compliance runbook and authoritative policy references](docs/COMPLIANCE.md) · [Implementation](compliance.py) · [Regression fixtures](tests/test_compliance.py)

A separate trusted-operator compliance ledger binds a current, independently reviewed policy snapshot and asset permissions to an exact final video and release manifest. All applicable checks must pass; missing evidence, expired or superseded snapshots, revoked rights, unresolved claims, wrong scope or changed media hold release. This is a conservative internal workflow, not a legal determination or platform approval.

| Policy / control | Current implementation |
|---|---|
| YouTube Partner Program | Review current account eligibility and monetization access using official evidence; no threshold-only approval. |
| Reused and inauthentic content | Evidence-backed originality and channel review distinct from copyright; local reference candidate screening. |
| Meta Partner and Content Monetization | Account/program standing, originality, IP, brand and native labeling review. |
| Runway commercial usage and terms | Review generation/provider terms, usage restrictions and applicable branding; third-party rights remain separate. |
| Copyright infringement detection | Local SHA-256 and sampled visual average-hash matching against authorized references; candidates, not infringement determinations. |
| Celebrity digital replica and voice | Separate scoped likeness and voice grants with reviewer, expiry, territory and evidence. |
| Music and soundtrack | Composition/synchronization and master-recording grants both required when music is declared. |
| Trademark and publicity | Explicit brand-use grant when declared; no deceptive endorsement; territorial legal review. |
| Advertising suitability and eligibility | Independent review of final content and platform suitability, not guaranteed ad revenue. |
| AI disclosure and sponsorship | Explicit declarations; native label/readiness required when applicable; public YouTube adapter sends supported fields. |
| C2PA and provenance | Exact video hash, reviewed external verifier report and manifest digest; failed verification blocks release. Not native C2PA cryptographic validation. |
| DMCA notice, takedown and counter-notice | Local case state machine and verified legal closure; unresolved copyright, voice, trademark or other claims hold affected assets. No automated legal notices or statutory deadline calculation. |
| Revenue disputes | Claim and resolution ledger with verified evidence; no payment escrow or automatic reversal. |
| Policy version tracking | Immutable operator-reviewed sources, version/retrieval date, expiry and evidence hash; newer applicable snapshot requires fresh review. No web crawler. |
| Jurisdiction and territorial compliance | Explicit reviewed jurisdiction checks and scope; worldwide rights required for public social publishing without geofencing. |
| Invalid advertising traffic | Authorized daily aggregate view and click-ratio anomaly triage; review required, not verified bot detection. |

### Repository integration

The commercial YouTube uploader requires the gate. The live Meta API exposes GET /api/projects/{id}/compliance-manifest/{platform} to the configured publisher; the returned release ID, manifest hash, creator and channel are used for independent review of the exact current approved render. POST /api/projects/{id}/publish checks that clearance before creating an export or publish attempt. Because the existing Meta adapter has no verified native disclosure support, synthetic or sponsored releases are held on that automated route and require a separately approved manual workflow with native disclosures. The container includes compliance.py; provision a separate writable private compliance DB and environment variable in deployment.

Set `CINEVERSE_COMPLIANCE_DB` for the integrated release paths. Use a separate private database from the commercial ledger. Run `python compliance.py --help` and `python -m unittest discover -s tests -p test_compliance.py`. Real policy reviews, signed licences, permissioned references, channel evidence, provider credentials and external legal/technical validation are required. No automatic Content ID, legal service, platform-approved monetization, C2PA signing, real royalty payment, or production certification is claimed. All existing README graphics and detailed creative intelligence documentation remain intact.
