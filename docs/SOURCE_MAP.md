# Source-to-architecture map

This is a direct navigation map rather than a claim of passing tests. The role names are registry IDs; the graph dynamically invokes workers rather than creating 25 nearly identical files.

| Concept | Source symbol |
|---|---|
| Domain registry | [DOMAINS, EVALUATORS, ALL_ROLES](../creator/agents/registry.py) |
| Native child graph and Send | [build_child, DOMAIN_GRAPHS](../creator/agents/domains.py) |
| Child fan-in and result merge | [execute_domain](../creator/agents/domains.py) |
| Master Command routing | [supervisor, build](../creator/runtime.py) |
| Director synthesis | [compose](../creator/runtime.py) |
| Independent tool-calling specialist | [specialist, structured](../creator/agents/model.py) |
| Independent evaluation | [assess, evaluate_domain](../creator/agents/model.py), [evaluation graph](../creator/agents/domains.py) |
| Structural check and feedback | [evaluate, repair, route](../creator/runtime.py) |
| Six memory layers | [record, read, context](../creator/memory.py) |
| Durable human approval | [review, graph, saver, approval](../creator/checkpoints.py) |
| Local/PostgreSQL application data | [PostgresConnection, db, project](../creator/store.py) |
| Job idempotency and worker | [submit, execute](../creator/jobs.py) |
| Real configured provider adapter | [configured, generate](../creator/media.py) |
| Audio/video assembly | [assemble](../creator/assembly.py) |
| Execution services | [RenderAgent, DistributionAgent, GovernanceAgent, CreatorIntelligenceAgent](../creator/execution.py) |
| API authorization and integration | [creator/api.py](../creator/api.py) |
| Meta distribution and insights | [publish, insight](../creator/meta.py) |
| Edits operator MCP | [main](../creator/edits.py) |

## Graphics

All 21 diagrams are SVG source files under [graphics](graphics/). Each corresponds to an implemented subsystem or clearly labeled proposed surface. Diagram lanes describe conceptual stages; only the master graph drawing uses actual routing topology. The five child diagrams show the selected role registry and the common quality and execution pipeline.

## Test mapping

- [Runtime tests](../tests/test_runtime.py): five domains, scene counts, model fallback, separate role sets, evaluator availability and repair.
- [API tests](../tests/test_api.py): identity, membership, vote uniqueness, revision invalidation, metrics, six memory records, interrupt/resume, confirmation and queue deduplication.
- [Specialist tests](../tests/test_specialist.py): mocked actual function-call response and scoped result round trip.

Live model/provider/Meta contracts, full render-media acceptance, infrastructure load, and security testing require separate configured execution.

## Meta Muse additions

| Concept | Source |
|---|---|
| Role router and native media | [creator/muse.py](../creator/muse.py) |
| OAuth MCP connector | [creator/meta_connector.py](../creator/meta_connector.py) |
| Vibes handoff and remix draft | [creator/remix.py](../creator/remix.py) |
| Muse unit tests | [tests/test_muse.py](../tests/test_muse.py) |
| API and UI integration | [creator/api.py](../creator/api.py), [web/app.js](../web/app.js) |
