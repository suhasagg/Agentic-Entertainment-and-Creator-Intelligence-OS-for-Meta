# Advanced Video Intelligence

The shared advanced layer builds on video_intelligence.py. This is a private operator pilot, not an official Netflix/Meta product. All celebrity likeness use and media processing require actual permission; operator declarations are not independently verified.

## Architecture
```mermaid
flowchart TD
 A[Approved video revision] --> B[Bounded sampled frame vision API]
 B --> C[Reviewed semantic observations]
 C --> D[Embedding index and scene-to-report graph]
 D --> E[Semantic evidence search]
 F[Verified fixed-horizon reports] --> G[Temporal train calibration holdout]
 G --> H[Prediction only if baseline beaten]
 I[Scene retention and safety review] --> J[Explicitly approved FFmpeg variant]
 J --> K[Private consented assignment and outcome ledger]
 K --> L[Comparison with uncertainty]
 E --> M[Creator dashboard]
 H --> M
 L --> M
```

| Capability | Implementation and boundaries |
|---|---|
| Multimodal vision | Opt-in three-frame sampled scene calls to a configured OpenAI-compatible vision model at api.openai.com. No audio interpretation in this route; existing audio checks and reviewed annotations remain separate. Maximum ten scenes per call. Results require human review; no identification or legal verification. |
| Semantic Video GraphRAG | Actual dense embedding API, normalized cosine ranking, scene/franchise/report evidence links; operator review before indexing. Not a distributed graph database or LLM answer synthesis. |
| Virality prediction | Logistic model for exceeding a user-defined views threshold within a fixed horizon, temporal train/calibration/test split, held-out Brier and reliability bins; refuses inference if baseline not beaten. Requires at least 100 distinct historical videos, each with authorized equal-horizon reports. No trained model or demonstrated accuracy is supplied. |
| Video refinement | Human-approved FFmpeg clip regeneration, exact input hash, safety hold check, no overwrite, fresh review required. This is a real trimmed variant, not semantic scene generation, automatic publishing or unrestricted self-improvement. |
| A/B testing | Private stable pseudonymous randomized assignment, consent, participant cap, one verified binary outcome per assignment, conservative completeness and sample checks. The operator supplies unique participant tokens and delivers the assigned cut manually; no native platform traffic routing. |
| Platform adapters | Existing YouTube report adapter; new authorized Meta Graph insights raw response adapter with configured version and metric fields; normalization remains explicit. Native Netflix private analytics unavailable. |
| Portal | Authenticated loopback-only HTML and JSON report endpoints; token-to-creator mapping, no cross-creator access, no state-changing web routes. Not a public celebrity SaaS portal. |

## Commands
Run from repo root using the same private DB as video_intelligence.py. Supply operator-reviewed JSON arguments. See tests for synthetic input examples. Set VIDEO_OPENAI_API_KEY, VIDEO_VISION_MODEL and VIDEO_EMBED_MODEL only in the local environment; model IDs must be authorized and compatible with the configured endpoints. Do not commit secrets. Only send media or text to the provider with permission for external processing.

```sh
python video_intelligence_advanced.py --db /private/creative.db semantic --input semantic.json --video /private/film.mp4
python video_intelligence_advanced.py --db /private/creative.db index --input index.json
python video_intelligence_advanced.py --db /private/creative.db semantic-search --input query.json
python video_intelligence_advanced.py --db /private/creative.db train-forecast --input training.json
python video_intelligence_advanced.py --db /private/creative.db predict --input prediction.json
python video_intelligence_advanced.py --db /private/creative.db edit --input edit.json --video /private/film.mp4 --output /private/variant.mp4
python video_intelligence_advanced.py --db /private/creative.db create-trial --input trial.json
python video_intelligence_advanced.py --db /private/creative.db assign --input participant.json
python video_intelligence_advanced.py --db /private/creative.db outcome --input outcome.json
python video_intelligence_advanced.py --db /private/creative.db trial-results --input results.json
python video_intelligence_advanced.py --db /private/creative.db meta-reports --input meta.json
python video_intelligence_advanced.py --db /private/creative.db serve --port 8787
python -m unittest discover -s tests -p 'test_video_intelligence*.py'
```

The portal accepts Authorization: Bearer TOKEN; set VIDEO_PORTAL_TOKENS to a JSON map from strong random tokens (at least 32 characters) to creator IDs. Use curl or a private reverse proxy that supplies authorization; no browser login flow is supplied. Bind remains loopback only. The CLI and database must be operator-restricted. API keys and raw frames are not retained by the module, but external provider retention policies apply. Consent revocation and deletion must be handled before public deployment.

Forecast input includes creator, platform, id, fixed_horizon_verified=true, horizon_days, view_threshold and rows with video, metric, released date. Features are pre-release metadata only. Require comparable platform reporting and check chronological splits, drift, repeated franchise effects, and prospective validation before using predictions commercially. A Brier improvement is not proof of calibration.

Semantic input: id, creator, video (registered ID), scenes (IDs), external_processing_authorized=true. Index adds semantic (observation ID) and operator_reviewed=true. Query: creator, query, external_processing_authorized=true. Edit: id, creator, video, metric, start/end seconds, approved_edit=true, rights_reconfirmed=true. The output needs a new registration and separate publishing approval. Trial: id, creator, control, variant, max_participants, approved_private_experiment=true. Assignment: creator, trial, participant_token, participant_consent=true. Outcome: creator, assignment, completed, operator_verified=true. Results: creator, trial. Meta input: platform, remote, fields, confirm=true; configure VIDEO_META_TOKEN and VIDEO_META_GRAPH_VERSION using approved platform access.

## Production gates
Live provider and platform acceptance tests, rights evidence and revocation verification, secure role authentication, media sandboxing, native channel experiments, full video/audio semantic understanding, creative generation provider integration, automated rights-reviewed edit orchestration, real payment rails, independently validated calibrated predictors, scaling and privacy controls remain external requirements. No public deployment or fully production-ready status is claimed.
