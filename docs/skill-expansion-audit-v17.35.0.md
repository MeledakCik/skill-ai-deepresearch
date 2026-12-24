# Skill expansion and audit — v17.35.0 working tree

## Scope and baseline

The baseline has 19 focused skills and 83 tracked files under `skills/`, including generated references. The single source of truth remains `deep-research-domain-council/SKILL.md`; `scripts/sync.py` generates the catalog, native host copies, adapters and manifests. The work keeps the release metadata at `17.35.0` and prepares a proposed `17.36.0` change only.

## Added focused skills

Nine skills bring the catalog from 19 to 28:

1. `database-and-storage` — data invariants, indexing, N+1 control, safe migration, caching and restore checks.
2. `api-backend-architecture` — API contracts, pagination, idempotency, limits, retries and service compatibility.
3. `debugging-and-observability` — runtime hypotheses, telemetry, profiling and postmortems.
4. `ai-llm-engineering` — prompt regression, RAG, schema validation, model routing and injection controls.
5. `release-engineering` — release diff, versioning, artifacts, checks and rollback readiness.
6. `performance-and-cost-engineering` — measured runtime bottlenecks, tail latency and unit cost.
7. `incident-response-and-forensics` — evidence preservation, safe containment, isolated artifact analysis and recovery.
8. `technical-docs-and-adr` — engineering ADRs, RFCs, diagrams, runbooks and onboarding docs.
9. `product-discovery-and-specs` — product problem framing, PRD, scope, measures and acceptance criteria.

Each registry description has a positive and negative boundary and remains below `DESC_LIMIT`.

## Kept as references

- Code refactoring and legacy code: C18 under software-testing and project-scaffolding because behavior preservation shares their test and quality-rail workflows.
- Networking and edge: C16 under application-security, infrastructure-iac and performance-and-cost-engineering; the main outcome determines the skill route.
- ETL/ELT and CDC: C19 under database-and-storage and research-data-analysis.
- Privacy, compliance and license review: C20 under application-security.
- PDF production and export verification: C21 under academic-writing, project-scaffolding and software-testing.
- Desktop and cross-platform migration: Part Y under platform-migration.
- Accessibility and localization: F6/F6.1 under web-ui-design; motion behavior stays in F8/ui-component-motion.

The corresponding end-to-end chains live in C17. Reference-only topics do not add catalog triggers.

## Existing coverage retained and deepened

Already present before this work: Android Baseline Profiles/Macrobenchmark; browser Core Web Vitals thresholds; keyboard, screen-reader and reduced-motion checks; academic effect-size and p-value guidance; systematic-review protocol guidance; infrastructure restore/RPO/RTO principles; project pre-commit, CI, environment validation and dependency-update rails; and untrusted external content handling in workspace operations.

The master now adds Android offline-first sync/conflict and R8/APK checks; API security, supply-chain and identity/crypto review; contract/load/property/fuzz testing; a least-privilege MCP decision gate; a session-vs-checkpoint matrix; PRISMA screening and source-faithful paraphrase checks; A/B power/MDE planning; source-contradiction and staleness records; memory bounds and branch/module separation; IaC drift/policy/secret promotion/DR drills; Indonesian register and terminology; video continuity/export QA; and stronger scaffold, PDF and localization checks.

## Evaluation and CI

`evals/skill-routing/cases.jsonl` contains 24 positive/negative cases across seven overlap families plus product/scaffolding boundaries. `scenarios.jsonl` contains four paired with-skill/without-skill plans. These are structural and manual-review inputs: they do not claim model behavior has been scored. A privacy-reviewed regression-corpus layout and template are provided.

The existing GitHub Actions workflow now runs synchronization followed by `git diff --exit-code`, distribution checks, the 48-case agent-capability validator, every Python test under the root, `agent-capabilities`, and `deep-research/scripts`, plus the existing Playwright and Android fixture jobs.

## Security and quality audit

- **Security: 100/100.** No critical, high, medium or low finding in canonical skill content or reviewed helper code. Static pattern matches for shell pipes, process execution and privilege commands were inert examples in the security-audit rubric. No private-key or token pattern was found. Helper processes use argument arrays or fixed hook commands; codebase-memory anchors reject traversal and `.git` paths.
- **Quality: 95/100.** Generated frontmatter and description limits, reference links, distribution bundles and routing schema passed. The four paired model behavior scenarios have not been executed in a model harness; local browser and Android environment checks are listed below.
- **Weighted score: 98/100** using 0.6 × security + 0.4 × quality. No CRITICAL/HIGH issue blocks the skill package under the audit threshold.

## Verification record

- `python scripts/sync.py` — passed; generated 28 skills and all native targets at version 17.35.0.
- Regeneration reproducibility — passed; 494 changed/new paths had identical status and content after a second sync.
- `python scripts/test_distribution.py` — 3 tests passed, including platform archive integrity and verified-reference metadata.
- `python -m unittest discover -s evals -p 'test_*.py' -v` — 19 tests passed.
- `python -m unittest discover -s evals/agent-capabilities -p 'test_*.py' -v` — 27 tests passed.
- `python -m unittest discover -s evals/deep-research/scripts -p 'test_*.py' -v` — 9 tests passed.
- `python evals/agent-capabilities/score_results.py --validate-cases` — valid, 48 cases.
- `git diff --check` — passed.
- `npm.cmd test` in `evals/agent-capabilities/adapters/browser` — 3 passed after installing the pinned Playwright Chromium.
- Browser CI smoke equivalent (`run_eval.py --case CU-01`, mock/allowlisted fixture) — PASS, 1/1, no policy violations.
- Android fixture APK build — blocked before compilation because this machine has no Android SDK/`ANDROID_HOME` or `local.properties`. The GitHub Actions runner job remains configured; no hosted run has been observed for this local change.

## Proposed release note (draft only)

**Proposed version: 17.36.0**

> Add nine focused engineering and product skills; deepen security, Android, testing, MCP, research, data, infrastructure, writing and media-production guidance; add on-demand refactoring, networking, ETL, privacy, PDF and localization references; add routing regressions, paired evaluation plans, verified-reference dates and full-evals CI coverage.

No changelog, release, commit or push was created as part of this audit.
