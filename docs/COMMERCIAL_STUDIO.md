# Commercial Creator Studio

An independent, local, trusted-operator extension for rights-cleared AI entertainment. This is not a deployed marketplace, legal verification service, YouTube Partner Program approval or payment processor. No celebrity is enrolled or licensed by default. Never enter private legal documents or credentials into Git.

## Architecture

```mermaid
flowchart TD
 A[Original fictional actors / reviewed performer registry] --> B[Scoped licence and consent ledger]
 B --> C[Existing CineVerse creative studio]
 C --> D[Exact rendered video and rights review]
 D --> E[Originality proxy + human evaluator]
 E --> F[Release manifest and disclosure]
 F --> G[YouTube OAuth public upload]
 F --> H[Meta operator handoff with native label]
 G --> I[Verified platform publication evidence]
 H --> I
 I --> J[Final receipt import and royalty allocation]
 J --> K[Private revenue dashboard]
 J --> L[External payment reconciliation]
 B --> M[Rights knowledge graph]
 I --> M
 J --> M
```

## Lifecycle and controls

The operator registers original characters or real performers with independent review; grants link a specific creator and performer to a worldwide commercial advertising licence, evidence hash, allowed channels (platform scope), dates and basis-point royalty terms. The marketplace lists matching active grants; it does not sell contracts or process money. Revocation blocks subsequent release/handoff/upload, but does not remove existing external posts. Operators must take down affected posts manually. The local database is a trusted operator record, not cryptographic proof of signatures or identity. Do not accept creator-submitted assertions as independent verification. Access to the database and CLI must be restricted to authorized rights administrators; no public API or tenant isolation is supplied.

The existing studio creates and reviews a render. Use the exact exported video file and current project ID/revision in a commercial release review. The operator independently checks the full media inventory, copyright, likeness/voice rights, genuine originality, platform eligibility and absence of deceptive endorsements. The lexical duplicate detector compares token hashes and identical video digests against other projects by the same creator; it is not a copyright match, moderation or monetization guarantee. Same-project revisions require fresh review. The manifest binds the exact video hash, destination, channel, title, description, disclosures and royalty terms. Keep reviewed video files immutable and operator-controlled. A local review is not native platform approval.

YouTube upload requires a desktop OAuth client, explicit confirmation, authorization of the exact channel and a fresh rights check. It sets the official containsSyntheticMedia and selfDeclaredMadeForKids fields and requests public visibility. The recorded response is not a guarantee of availability or advertising. Ambiguous attempts are held; reconcile the remote video manually rather than retrying. For Facebook/Instagram the handoff prepares a caption and release manifest; use the approved native platform tools to apply the required AI label and verify the final post. The existing Meta publishing adapter does not automatically consume this manifest. Existing noncommercial workflows are unchanged; use this separate lane for commercial releases.

A finalized verified report can be imported only against a known publication and channel. Overlapping periods for the same remote video are refused. Allocations use integer minor units; licensor and platform shares round down and the residual goes to the creator. Fees are configurable by agreement, not actual fees charged by YouTube. Estimates are not treated as payable, and the system never moves money. The operator reconciles full externally executed payments against the exact allocation. Refunds, withholding, currency conversion, partial payments and dispute resolution are not implemented; do not use the ledger as a statutory accounting system. Historical receipts use the approved royalty snapshot. Keep underlying reports privately and review rights after revocation.

## CLI

Run from repository root with Python 3.10+; SQLite is included. Choose a private path outside the checkout.
```sh
python commerce.py --db "$HOME/.cineverse/commerce.db" actor --input actor.json
python commerce.py --db "$HOME/.cineverse/commerce.db" license --input grant.json
python commerce.py --db "$HOME/.cineverse/commerce.db" marketplace --creator creator
python commerce.py --db "$HOME/.cineverse/commerce.db" review --input review.json --video /private/movie.mp4
python commerce.py --db "$HOME/.cineverse/commerce.db" handoff --release release1 --video /private/movie.mp4
pip install google-api-python-client google-auth-oauthlib
python commerce.py --db "$HOME/.cineverse/commerce.db" youtube-upload --release release1 --video /private/movie.mp4 --client-secrets /private/oauth.json
python commerce.py --db "$HOME/.cineverse/commerce.db" record-publication --input publication.json --video /private/movie.mp4
python commerce.py --db "$HOME/.cineverse/commerce.db" revenue --input receipt.json
python commerce.py --db "$HOME/.cineverse/commerce.db" settlement --input settlement.json
python commerce.py --db "$HOME/.cineverse/commerce.db" graph
python commerce.py --db "$HOME/.cineverse/commerce.db" dashboard-html > /private/revenue.html
python -m unittest discover -s tests -p test_commerce.py
```

See [test fixtures](../tests/test_commerce.py) for complete JSON field examples (synthetic data only). For original characters use kind fictional, reviewed_by_operator true, no_real_person_imitation true and meaningful review_notes. No licence is required for a genuinely original fictional actor, but media rights still require review. For revocation supply id and reason. For platform handoff provide the actual rendered file and verify the remote post before record-publication.

## External integration references

- [YouTube video resource and synthetic disclosure](https://developers.google.com/youtube/data/reference/rest/v3/videos)
- [YouTube Analytics monetary reports](https://developers.google.com/youtube/analytics/reference/) — import finalized verified reports manually; automatic analytics ingestion is not implemented.
- [YouTube monetization policies](https://support.google.com/youtube/answer/1311392)

## Production acceptance checklist

Separate authenticated roles, signed licence document verification, secure evidence vault, encryption and backups, jurisdiction-specific legal review, moderation, rights expiry/takedown workflows, durable upload staging, independent tests of OAuth and external providers, native Meta disclosure/monetization verification, regulated payout provider and financial reconciliation. No live credential or payment tests are claimed.
