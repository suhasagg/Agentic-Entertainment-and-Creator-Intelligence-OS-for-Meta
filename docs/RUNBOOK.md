# Private pilot operations runbook

## Local startup

Copy .env.example to .env and replace the sample creator keys with distinct random strings of at least 24 characters. Keep MEDIA_LIVE=0 and META_LIVE_PUBLISH=0. Start docker compose up --build. Open http://127.0.0.1:8000. Enter the configured bearer token. Do not expose the private pilot to arbitrary internet users.

## Durable deployment

Set a URL-safe random POSTGRES_PASSWORD in .env; use docker compose --env-file .env -f compose.production.yaml up --build. The migration service initializes the PostgreSQL checkpointer. The app initializes its application schema; API and worker use shared PostgreSQL, Redis and media volume. The PostgreSQL and Redis services are not host-published. This does not migrate existing SQLite application data; start a new database or perform an explicitly validated migration. Back up both stores and the media volume; verify restoration before actual usage.

For standalone configuration, set APP_POSTGRES_DSN and CHECKPOINT_POSTGRES_DSN and initialize the saver with python -m creator.checkpoints. Set REDIS_URL and run rq worker --url "$REDIS_URL" creator. The app can also run with SQLite and a Redis worker on the same shared volume.

## Creative workflow

1. Select one of five experiences. Enter an original premise, consenting characters, genre, era and preferences. Optionally upload an image you control; attest rights and consent.
2. Generate a plan. Inspect the domain-specific five role outputs, provider labels, tool trace, evaluator assessments, and the scene plan. Without a configured model all model scores remain unavailable.
3. To revise, enter the new brief and select Revise. The prior world memory is retrieved; approval and render are cleared. Inspect six-layer memory using the owner-only endpoint or UI.
4. Invite another registered user for social cinema. They can access the project, vote, comment and load the private video. Host play/pause publishes a playback position; another participant clicks Sync to host. There is no public discovery feed or automatic contact action.
5. For a storyboard, click Render preview or queue render. For generated-media assembly, create media jobs first, verify finished artifacts, then queue assemble before creating another render in that revision.
6. Load the private video and review it. The review endpoint persists an interrupt. Approve with rights and distribution confirmation; it resumes the graph. Publish is a separate explicit action.

## Optional LLM

Set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL for a trusted OpenAI-compatible provider that supports function calling and JSON response format. Each specialist and evaluator may use up to two requests; the director one. Maximum three planning passes. A configured provider receives creative text and bounded prior memory; private image bytes are not sent by the LLM client. Avoid sensitive information in briefs. Configure a real provider budget and rate limits before shared usage. If unsupported or unavailable, results are labeled fallback or not evaluated.

## Optional paid media

Set MEDIA_LIVE=1 only after reviewing provider terms and cost. Set REPLICATE_API_TOKEN and each desired REPLICATE_*_VERSION to an actual pinned 64-hex version ID. Configure the matching PROMPT_FIELD and INPUT_JSON for that model's real input schema; no bundled model version is asserted. Use models that support original licensed content and non-impersonating voices. A generation request requires an owner confirmation and queues one paid prediction per revision/kind/scene. Only the first media output is retained. Polling and file normalization have limits. Review media before assembly and publishing. Job outputs are private and do not automatically publish.

If a job is dispatch_unknown, inspect Redis using the recorded job ID. If running/manual_reconciliation after a crash or timeout, inspect the provider prediction ID and billing; do not blindly rerun a paid request. There is no automatic redispatch/reset or provider recovery endpoint. If a render or assembly fails, inspect worker logs and revise before creating a new job. Old revision artifacts are not publicly accessible through the current-revision endpoint, but retention/deletion is still an operational requirement.

## Optional Meta and Edits

Keep live publish off until eligible Page/professional IG accounts, approved permissions, appropriate Graph API version and HTTPS media export are verified. Configure designated META_PUBLISHER and server-held tokens. Route the export endpoint over TLS; keep private workspace routes protected. Use appropriate AI disclosure required by the platform and verify rights beyond self-attestation. A publishing timeout needs manual reconciliation using recorded remote IDs. Configure META_FACEBOOK_INSIGHT_FIELDS or META_INSTAGRAM_INSIGHT_FIELDS only with supported metric names, then use the live insights endpoint.

Edits: install the actual compatible desktop MCP server on the operator workstation, install mcp, set EDITS_MCP_COMMAND and EDITS_MCP_ARGS, run python -m creator.edits to discover its actual tools. Set a narrow EDITS_ALLOWED_TOOLS list and require --confirm for explicit tool invocation. No guessed tool names or automatic mutations.

## API map

All /api routes require bearer identity.

| Route | Operation |
|---|---|
| POST /api/assets | Upload authorized image |
| GET/POST /api/projects | List/create project |
| GET /api/projects/{id} | Read project |
| POST .../revise | New creative revision |
| GET .../memory | Owner-only six-layer memory |
| POST .../invite, .../comments, .../vote, .../playback | Social operations |
| GET .../social, .../video | Shared review/playback |
| POST .../render | Synchronous local render |
| POST/GET .../jobs | Confirmed async submission / ledger |
| GET .../jobs/{job}/artifact | Private artifact |
| POST .../review, .../approve | Checkpoint interrupt / resume |
| POST .../publish | Explicit external distribution |
| GET .../publishing | Remote mutation ledger |
| POST .../metrics, GET .../intelligence | Manual aggregate creator intelligence |
| GET .../live-insights/{platform} | Configured live provider metrics |
| GET .../audit | Owner audit history |

## Development and verification

Python 3.12, FFmpeg and DejaVu fonts are recommended. Install requirements, export local environment values and run uvicorn creator.api:app --host 127.0.0.1 --port 8000. Run python -m compileall creator, pytest -q, node --check web/app.js and XML parsing for all docs/graphics SVGs. CI defines SQLite and PostgreSQL jobs. The suite uses local or mocked provider calls, not paid media or Meta publishing. Actual provider and production deployment acceptance tests are separate. Inspect GitHub Actions for the latest run outcome.

## Muse Model API and connector

Follow [META_MUSE.md](META_MUSE.md) for model configuration, native image jobs, transcript and segmentation processing, external OAuth MCP deployment, and manual Vibes handoff. Do not enable live flags before budget and geographic/account eligibility checks.
