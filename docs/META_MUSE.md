# Meta Muse, Meta AI and Vibes integration

**Model catalog checked 2026-12-03.** This is independent reference code, not an approved Meta connector or live deployment.

![Meta Muse routing](graphics/17-muse-routing.svg)

## Latest documented hosted models

| Model | ID | Role in this repository |
|---|---|---|
| Muse Wonder | `muse-wonder-1.0` | Director synthesis and remix/episode planning |
| Muse Spark 1.3 | `muse-spark-1.3` | Narrative-intensive creative specialists and all four evaluators |
| Muse Ember (November 9, 2026) | `muse-ember-1.0` | Routine specialists, scoped tool tasks |
| Muse Image | `muse-image-1.0` | Native image job, one PNG per confirmed scene |
| Muse Voice Transcribe | `muse-voice-transcribe-1.0` | File transcription and turn-timed SRT captions |
| Segment Anything Model 3.1 | `sam-3.1` | Authorized still-image segmentation; raw provider response |

The master LangGraph supervisor remains deterministic: the experience explicitly selected by the user determines routing. Wonder handles high-complexity synthesis, not a fabricated model-controlled supervisor. Each specialist retains its scoped context function and Pydantic result validation. With `LLM_PROVIDER=muse`, model calls use the official fixed base URL `https://api.meta.ai/v1`, bearer Model API key and role-specific reasoning effort. The generic provider mode remains available. Provenance records actual model IDs for successful director, specialist and evaluator calls; local fallback is not a claim of successful Muse inference.

Wonder Full is exclusive to Muse Code, not a Model API ID. Muse Spark Open and Muse Glimmer can be deployed through separately hosted compatible inference runtimes; use generic provider settings and the real model ID from that runtime. This repository does not download or serve those weights. Muse Voice Transcribe is speech-to-text, not speech synthesis; video, voice synthesis and music use the existing separately configured media provider.

## Native media APIs

![Media APIs](graphics/18-muse-media.svg)

- **Image:** confirmed `muse_image` job invokes `POST /images/generations` with the official model, one image, PNG/base64 and aspect ratio. Hosted search/shell tools are disabled in the image request. The response is bounded, decoded and re-encoded using Pillow; the artifact enters the existing private assembly pipeline. When a scene has both standard and Muse image outputs, Muse output takes precedence. Video clips take precedence over stills.
- **Transcription:** owner confirms processing current render audio. FFmpeg extracts mono 24 kHz WAV, then the adapter sends a multipart request to `POST /asr/transcribe`. The endpoint returns transcript and turn boundaries; the application creates SRT text, not word-level alignment. A silent storyboard cannot be transcribed. No automatic subtitle burn-in is claimed.
- **SAM:** owner explicitly selects a current-project image asset and concept. The adapter sends a bounded base64 image with `input_text` and `input_image` to the Responses API. It returns the provider envelope; a mask compositing UI and video tracking are not implemented.
- External media operations require `MUSE_MEDIA_LIVE=1` and credentials. Explicit UI confirmation is required for each paid operation. No automatic retry of mutations. Image job state uses the existing durable queue; synchronous transcription and segmentation do not have a durable provider-job ledger.

## Meta AI / Muse personal agent connector

![Connector](graphics/19-meta-ai-connector.svg)

`python -m creator.meta_connector` runs a separate MCP Streamable HTTP server using the SDK. It expects a deployed external OAuth authorization server with token introspection. Configure an exact HTTPS issuer, resource/audience, introspection URL, client credentials, and explicit OAuth subject to workspace-user mappings. The verifier requires active, unexpired tokens with matching issuer, audience and `creator.read` scope; workspace API ACLs still apply. Use TLS reverse proxy and protect the workspace service. The app does not implement an authorization server or dynamic client registration; configure these through an external identity provider if the connector program requires them. No self-issued or arbitrary token is trusted.

| Tool | Behavior |
|---|---|
| list_projects | Scoped project summaries |
| get_production_status | Current revision, scene count, render and approval status |
| get_creator_intelligence | Aggregate metrics and recommendations |
| get_production_jobs | Owner-authorized job status without external IDs |
| get_creative_space | Dashboard-style summary and suggested next step |
| draft_creative_brief | Typed draft with all rights attestations false; no saved project |

No connector tool spends money, modifies project state, approves media or publishes. This conservative boundary preserves explicit user decisions in the creator workspace. Meta's connector program requires onboarding/access and approval; this code has not been registered with Meta. Test the SDK, OAuth flow, client compatibility and connector policy before exposing it.

## Vibes and Muse Spaces

![Vibes](graphics/20-vibes-workflow.svg)

The remix endpoint uses Wonder when configured, preserving the current fictional world bible and generating a draft premise, hook and changes. It never creates or publishes a revision automatically. An owner can retrieve handoff metadata and download the current approved video; the metadata includes a caption, remix prompt, world context and format hint. Vibes import is conditional on actual product support; no official direct Vibes publishing API has been verified.

![Workspace](graphics/21-muse-spaces-memory.svg)

Muse's recent consumer Spaces and memory/focus features motivate a dashboard-ready creative workspace. The local web dashboard, scoped project memory and get_creative_space tool provide related application capabilities; they do not create native Muse Spaces or access private Active Memory / Active Focus. Native product integration remains a future partner interface.

## Enable and test

1. Verify Meta Model API geographic/account eligibility and current terms, then obtain a Model API key.
2. Set `LLM_PROVIDER=muse`, `MODEL_API_KEY` and leave `MUSE_MEDIA_LIVE=0` for initial text workflow tests. Actual hosted reasoning calls are billed by provider.
3. Run the private stack, generate a project, inspect director/specialist/evaluator model provenance. Test all five experiences. Enable media only after checking budget and permissions.
4. For image generation, run Redis/RQ, submit a Muse Image job from the workspace, inspect the completed artifact and assemble before creating a render for that revision.
5. Use caption and segmentation buttons only after consent for sending actual media to Meta. Review all output. Approval and Reels publication remain separate.
6. Configure a real external OAuth authorization server, subject mapping and HTTPS resource URL before running the MCP server. Test audience mismatch and account ACLs; apply to the connector program separately.
7. Download Vibes handoff only after approving the exact revision. Import manually if the product allows it.

## Official references

- [Model overview](https://dev.meta.ai/docs/overview)
- [Model selection and Wonder Full availability](https://dev.meta.ai/docs/choose-a-model)
- [Muse Ember release](https://dev.meta.ai/resources/blog/build-with-muse-ember)
- [Muse Wonder release](https://dev.meta.ai/resources/blog/build-with-muse-wonder)
- [Chat completions](https://dev.meta.ai/docs/protocols/chat-completions)
- [Image generation](https://dev.meta.ai/docs/image-generation)
- [Speech to text](https://dev.meta.ai/docs/speech-to-text)
- [SAM](https://dev.meta.ai/docs/sam/overview)
- [Meta AI connectors](https://dev.meta.ai/products/connectors)
- [Geographic use policy](https://dev.meta.ai/legal/geographic-use-policy)

No credentials were available for live calls. API schemas are implemented against documented contracts, not validated through a real account. Latest native product capabilities are not assumed to be available as developer APIs.
