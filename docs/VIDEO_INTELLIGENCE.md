# Celebrity Creative Intelligence and Video Analytics

Independent private operator reference. The module works with locally exported, rights-cleared videos, explicit performer consent and authorized aggregate reports. It is not a deployed analytics service, a celebrity identity detector or a guarantee of advertising eligibility. Existing publishing, rights and commercial approval gates remain unchanged. No analytics report authorizes a new likeness use.

![Video intelligence feedback architecture](graphics/video-intelligence.svg)

## Architecture

```mermaid
flowchart TD
 A[Reviewed local video and scene manifest] --> B[FFprobe and sampled FFmpeg analysis]
 C[Authorized platform aggregate reports] --> D[Revision-scoped metrics ledger]
 E[Anonymized feedback and reviewed semantic annotations] --> D
 B --> F[Scene retention and quality report]
 D --> F
 F --> G[Rights-aware human review and draft refinement]
 F --> H[Creative graph evidence retrieval]
 F --> I[Controlled experiment comparison]
 F --> J[Private creator dashboard and historical baseline]
 G --> K[Existing creative studio: manual approved new brief]
 K --> A
```

## Capabilities and limits

| Role / application | Implemented baseline |
|---|---|
| Video understanding / segmentation | Local FFprobe metadata, grayscale sampled frame differences, cut candidates; operator-provided scene boundaries. Not a semantic video model or precise shot detector. |
| Cinematic quality | Exposure proxies, audio stream and sampled level checks; human-reviewed visual/continuity/audio notes. |
| Audience retention | Nearest timestamp samples within bounded tolerance, scene entry/exit differences, explicit report period and revision. Repeat viewing can exceed 100%; changes are associations, not causal attribution. |
| Celebrity intelligence | Explicit authorized performer tags, genre, franchise and per-video reports; no facial recognition or individual viewer profiling. |
| Sentiment | Simple English word-count proxy, aggregate counts, no raw comment persistence; not validated multilingual sentiment or emotion inference. |
| Narrative / trailer / sport / product placement | Scene tags, retention evidence and operator annotations support editorial analysis; no automated action recognition or ad-lift claims. |
| Brand safety / copyright / digital actor / dubbing | Reviewed human or model annotations; holds block draft refinement. No automated likeness, copyright matching, safety certification or subtitle translation model. |
| Creative experimentation | Comparison of a preregistered randomized disjoint binary completion experiment, approximate unadjusted 95% interval. Operator must verify assignment and sample validity; not a randomization or rollout service. |
| Virality / trend analysis | Descriptive completion-rate history across distinct videos, minimum five; not a calibrated predictive model or revenue forecast. |
| Revenue intelligence | Imported per-report revenue and revenue per thousand views in integer currency minor units (derived rate may be fractional); no actual payment or revenue guarantees. |
| Video GraphRAG / franchise memory | Lexical retrieval linking scene tags, performers, franchises and report IDs, not semantic embeddings or LLM retrieval. |
| Refinement | Reviewed draft direction and evidence-bound recommendations; transfer to existing creative workflow manually, no automatic rendering, publishing or autonomous model changes. |
| Creator dashboard | Private local HTML summary and detailed JSON report; no hosted multi-user dashboard. |

## Operation

Python 3.10+, FFmpeg and FFprobe required for actual local analysis. Optional YouTube reports require google-api-python-client and google-auth-oauthlib, a desktop OAuth client and authorization for the channel. Run from the repository root. Use a private database outside the checkout. Full synthetic JSON fixtures are in tests/test_video_intelligence.py. Do not commit real analytics, private footage, credentials or identifying comments.

```sh
python video_intelligence.py --db /private/creative.db register --input video.json --video /private/film.mp4
python video_intelligence.py --db /private/creative.db import-metrics --input metrics.json
python video_intelligence.py --db /private/creative.db feedback --input feedback.json
python video_intelligence.py --db /private/creative.db annotations --input annotations.json
python video_intelligence.py --db /private/creative.db report --video v --metric m
python video_intelligence.py --db /private/creative.db experiment --input experiment.json
python video_intelligence.py --db /private/creative.db forecast --creator creator --platform youtube
python video_intelligence.py --db /private/creative.db graph --creator creator --query dialogue
python video_intelligence.py --db /private/creative.db refine --input refinement.json
python video_intelligence.py --db /private/creative.db dashboard-html --creator creator > /private/dashboard.html
python -m unittest discover -s tests -p test_video_intelligence.py
```

YouTube optional retrieval:
```sh
python video_intelligence.py --db /private/creative.db youtube-reports --client-secrets /private/oauth.json --remote VIDEO_ID --start 2026-01-01 --end 2026-01-31
```

The returned raw reports require operator mapping into the normalized schema. Convert estimatedMinutesWatched to seconds and elapsedVideoTimeRatio to seconds using the exact video duration. Do not invent completions or impressions if unavailable. Preserve source evidence hash and scope; omit unavailable fields. Retention ratios are not unique-viewer survival probabilities. Meta Graph insights or native exports and studio playback reports can use the same authorized import interface after reviewing metric definitions and revision/remote ID mappings. Netflix private data access is not supplied. Avoid combining non-equivalent metrics across platforms. Revenue estimates must not be used as payable receipts; use the separate commercial accounting engine when available.

## Creative improvement example

A creator registers version 1, imports a report showing early drop-off, reviews the report with the performer, creates an approved draft brief, and manually submits a new edit to the existing studio. Register the exact revised video separately. Compare only valid matched experiment cohorts. Store new evidence; do not claim higher engagement without measured results. Recommendations do not replace artistic judgment, rights review or publication approval.

## Production acceptance

Operator trust is the current boundary; no tenant-isolated API, signed consent verification, retention/deletion workflow, production data warehouse, live Meta/Netflix analytics connector, semantic video model, calibrated virality or revenue predictor, causal experimentation platform or automatic re-edit is included. FFmpeg analysis must be sandboxed and resource limited for untrusted files. Tests use mocked media extraction, not real provider calls. Do not expose CLI or database to untrusted users. Audit access, authorize aggregate data, review provider terms and validate all platform integrations before deployment.

## Repository-specific workflow

Facebook and Instagram Reels; normalize authorized output from creator/meta.py and the existing live-insights route into the import schema. Muse transcription can support separately reviewed annotations.
