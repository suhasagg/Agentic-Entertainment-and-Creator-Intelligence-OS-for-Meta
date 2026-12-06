# Copyright, rights and monetization compliance

Independent conservative operator gate. Not legal advice, a legal rights verifier, platform approval, or a complete implementation of third-party terms. Actual current policy texts, contracts and territorial law must be reviewed by authorized people before release. Do not commit claims, private legal evidence, personal identities, tokens or media.

## Policy source registry

The source registry in compliance.py is a curated starting point, not a copy or real-time synchronized feed. Reference sources checked December 6, 2026; an operator must verify their own effective policy version and applicability before use.

| Scope | Official reference and review |
|---|---|
| YouTube Partner Program | [Eligibility](https://support.google.com/youtube/answer/72851): verify channel status and monetization product access; do not infer eligibility from subscriber counts alone. |
| Originality and reused/inauthentic content | [Channel monetization policies](https://support.google.com/youtube/answer/1311392): review authentic contribution and channel-level repetitive or reused content separately from permission. |
| Advertising suitability | [Advertiser-friendly guidelines](https://support.google.com/youtube/answer/6162278): review the actual final film and metadata. |
| Synthetic disclosure | [YouTube AI disclosure](https://support.google.com/youtube/answer/14328491): use native disclosure where applicable; a caption alone is not a substitute. |
| Paid promotion | [YouTube sponsorship and endorsement guidance](https://support.google.com/youtube/answer/154235): verify native declaration and local advertising obligations. |
| Invalid traffic | [YouTube invalid traffic](https://support.google.com/youtube/answer/10285842): no artificial traffic or click manipulation; report anomalies and reconcile platform adjustments. |
| Meta | [Eligibility and policy status](https://business-auth.facebook.com/business/learn/lessons/understand-monetization-eligibility-status), [monetization programs](https://business.facebook.com/business/goals/monetize-content), [IP policy](https://www.meta.com/help/policies/3234337743488413/), [AI labeling](https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/). Verify Partner and Content Monetization Policies, program status, originality, native labels, branded content and account standing in current official dashboards. |
| Runway | [Commercial usage rights](https://help.runwayml.com/hc/en-us/articles/18927776141715-Usage-rights), [Terms](https://runway.com/terms-of-use), [Usage Policy](https://runway.com/safety/usage-policy). Provider permission does not grant copyright, voice, likeness or trademark rights in third-party inputs; review API terms and branding requirements. |
| Copyright and music | [US Section 512](https://www.copyright.gov/512/), [India Copyright Act Section 14](https://ipindia.gov.in/acts/copyright-act-1957/section-14-5), [YouTube copyright resources](https://support.google.com/youtube/answer/2797466). Review composition/sync and master recording permissions separately, territory and distribution terms. |
| Digital replica / publicity | [US Copyright Office AI resources](https://www.copyright.gov/ai/). Obtain express, scoped performer and voice consent, review applicable local publicity/privacy, contract and advertising law; there is no universal worldwide rule. |
| Provenance | [C2PA specifications](https://spec.c2pa.org/post/contentcredentials/). Record external verifier report, manifest digest and operator-reviewed trust status; no signing or native cryptographic validation is implemented. Missing credentials must be reviewed and do not prove wrongdoing. |
| Studio | Actual studio acquisition, franchise, talent and territory contracts govern; no Netflix publishing or monetization API supplied. |

## Architecture

```text
Reviewed policy snapshots + signed/original rights evidence
  -> asset grant scope (creator, use, territory, dates, platform)
  -> authorized local exact/visual screening + provenance review
  -> channel-level traffic anomaly triage + native disclosures
  -> independent final release review bound to video and manifest
  -> fresh fail-closed commercial gate
  -> platform/operator handoff (external platform decision)
  -> claims/takedown and revenue dispute ledger
  -> re-review upon expiry, withdrawal, new policy snapshot or claim
```

| Control | Implementation / limits |
|---|---|
| Policy knowledge graph and versioning | Immutable reviewed snapshots with source URL, version/retrieval date, evidence digest, reviewer and expiry (max 90 days). Newer applicable snapshots require new review. Graph export links evidence; no automatic web crawling or legal reasoning. |
| Copyright / actor / voice / trademark / music | Per-asset grant with distinct reviewer, evidence, creator, rights, dates, territory and platforms. Likeness and replicated voice require separate permission; both music composition sync and recording master rights are required for soundtrack use. |
| Matching | Local SHA-256 and five sampled average-hash frames against a permissioned reference library. Match candidates require review; false positives/negatives expected. No Content ID, music matching or internet-wide infringement detection. |
| C2PA | Record externally reviewed verifier report and manifest hash, bind to exact media, hold failed verification. Not cryptographic proof; use trusted independent C2PA verification. |
| YPP / Meta / ads / Runway / jurisdiction | Explicit evidence-backed pass/hold checks for every applicable rule, human review and policy freshness. No automatic account eligibility or ad category determination. |
| Invalid traffic | Heuristic view spikes and high click ratio using authorized consecutive daily reports; anomaly review required. Not fraud classification, detection of bots or platform enforcement. New channels without sufficient data need external review; this conservative gate holds absent a qualifying report. |
| Claims / takedown / counter-notice | Append-only state transitions (open hold, notified, externally disabled, counter-notice, legal review, verified closure). Open claims block affected assets/video. Do not automate legal deadlines or send notices; counsel/operator must handle applicable jurisdiction and platform process. |
| Revenue disputes | Same claim hold workflow with revenue/traffic type; not a payment escrow or actual refund service. Accounting records and existing external releases require separate operator reconciliation/takedown. |
| Release enforcement | Bind exact final video hash, commercial manifest hash, creator, channel, platform, grant term, disclosure flags and policy snapshot. Gate rechecks current evidence; cannot revoke an already-posted external file. |

## Commands

Python 3.10+; FFmpeg/FFprobe for local screening. Run as an authorized operator using a private SQLite file outside Git. See tests/test_compliance.py for complete fictional JSON examples. Do not mistake fixture attestations for real evidence.

```sh
python compliance.py --db /private/compliance.db rules --input scope.json
python compliance.py --db /private/compliance.db snapshot --input reviewed-policies.json
python compliance.py --db /private/compliance.db grant --input grant.json
python compliance.py --db /private/compliance.db reference --input ref.json --video /private/authorized-reference.mp4
python compliance.py --db /private/compliance.db screen --input screen.json --video /private/final.mp4
python compliance.py --db /private/compliance.db provenance --input verifier-review.json --video /private/final.mp4
python compliance.py --db /private/compliance.db traffic --input channel-report.json
python compliance.py --db /private/compliance.db review --input release.json --video /private/final.mp4
python compliance.py --db /private/compliance.db gate --input gate.json --video /private/final.mp4
python compliance.py --db /private/compliance.db claim --input claim.json
python compliance.py --db /private/compliance.db claim-event --input event.json
python compliance.py --db /private/compliance.db graph
python -m unittest discover -s tests -p test_compliance.py
```

Review input id must match the commercial release/submission ID if integrated; release_hash must equal the existing commerce review_hash (or studio manifest_hash). For ordinary YouTube/Meta release set exact platform/channel/creator, declarations, all required checks and inventory. The compliance gate can be called independently for other manual workflows. All evidence attestations are operator inputs, not verified digital signatures. Current expiry, revocations, match candidates and claim state are checked on every gate.

## Operational gaps

No automatic legal notice submission, copyright database, validated audio matching, policy crawler, real payment escrow, live platform certification, full jurisdiction rules database, C2PA signing or secure multi-tenant administration. Do not expose the trusted CLI publicly. Use authorized legal review and evidence storage, independently verify claims and source policies, sandbox media tools, add durable audit/access controls, and test all external releases before commercial operation.

## Repository-specific release integration

The commercial YouTube uploader requires the gate. The live Meta API exposes GET /api/projects/{id}/compliance-manifest/{platform} to the configured publisher; the returned release ID, manifest hash, creator and channel are used for independent review of the exact current approved render. POST /api/projects/{id}/publish checks that clearance before creating an export or publish attempt. Because the existing Meta adapter has no verified native disclosure support, synthetic or sponsored releases are held on that automated route and require a separately approved manual workflow with native disclosures. The container includes compliance.py; provision a separate writable private compliance DB and environment variable in deployment.

For connected release paths set CINEVERSE_COMPLIANCE_DB to an absolute private SQLite path **different from the commerce/studio database** to avoid lock contention. For YouTube, Facebook and Instagram, both the release territory list and every applicable grant must use `["WORLDWIDE"]`, since the implementation cannot enforce geographic restrictions. Studio releases can use explicit country codes or a worldwide grant; the reviewed delivery scope and window must match the acquisition exactly. A new review, expired policy or rights withdrawal requires fresh clearance; recheck before any external action. A separate gate is not a platform certification, and external posts cannot be automatically recalled.
