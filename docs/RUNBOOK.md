# Private pilot runbook

1. Copy .env.example to .env. Replace both sample tokens with distinct random strings (e.g. python -c "import secrets; print(secrets.token_urlsafe(32))"). The .env file is ignored by Git.
2. Leave META_LIVE_PUBLISH=0. Start docker compose up --build. Open http://127.0.0.1:8000 and enter the configured token.
3. Select one of the five modes, enter an original premise, optionally upload an image you control, attest rights, generate a plan. Review the trace. Render the storyboard, load the private video, review and approve.
4. For social cinema, create a second configured user, invite that user and open another browser session. Load the shared project and video, add comments and vote. Host playback is owner-only; participants manually synchronize.
5. Enter manual aggregate metrics and inspect recommendations. To continue an episode, enter the new brief and revise the selected project; prior world bible is passed to the next generation. A revision resets prior approval and render.
6. Optional model: configure a trusted OpenAI-compatible base URL, key and model. Creative brief text is sent to that provider; uploaded image bytes are not. The UI identifies fallback execution. Never put credentials or sensitive personal information in a brief.
7. Optional Edits: on a compatible Mac, install the vendor's Edits MCP server following its actual setup instructions. Install mcp, set EDITS_MCP_COMMAND and EDITS_MCP_ARGS to the actual local launch command and arguments, run python -m creator.edits to discover tools. For any mutation set EDITS_ALLOWED_TOOLS to a narrow list and use python -m creator.edits --tool REAL_TOOL_NAME --arguments '{}' --confirm. This is an operator bridge, not autonomous in-app editing; no actual tool names are assumed.
8. Live publishing: configure a Meta app and eligible Facebook Page/linked IG professional account. Obtain approved permissions and server-managed tokens, set account IDs, META_PUBLISHER and a trusted HTTPS PUBLIC_BASE_URL reachable by Meta's fetcher. Route the export endpoint over TLS; keep the rest private. Only after sandbox testing enable META_LIVE_PUBLISH=1. Review AI labeling and content rights; platform-specific disclosure requirements may exceed the caption label. The operator explicitly confirms each publish action.
9. If publishing times out or a worker crashes, inspect /api/projects/{id}/publishing and the account's Meta UI; use the recorded remote ID if present. Do not retry blindly. This version deliberately has no reset endpoint. An operator must reconcile the durable row after verifying the remote outcome. A stuck nonterminal row blocks revision; treat that as a fail-closed condition.
10. Backup the SQLite database using its online backup mechanism and copy the private asset/render directories with consistent snapshots. Restrict filesystem and token access. There is no automated retention/deletion process; avoid real private data until one is implemented.

## Local development

Install Python 3.12, FFmpeg and DejaVu fonts. Create a venv, pip install -r requirements.txt, export configuration in your shell, and run uvicorn creator.api:app --host 127.0.0.1 --port 8000. API documentation is at /docs. Run pytest -q. The CI definition runs compilation and tests, but does not exercise live Meta endpoints.

## API summary

All /api routes require a bearer token. POST /api/assets multipart image. GET/POST /api/projects. GET /api/projects/{id}. POST suffixes revise, invite, comments, vote, playback, render, approve, publish and metrics. GET suffixes social, video, publishing, intelligence and audit. /export/{token} is a limited public approved video download. /health is public.
