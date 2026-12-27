# Skill Expansion Audit v17.38.0 — Cross-channel live evaluation

## Decision

Deepen the existing agent-evaluation, software-testing, application-security, and MCP guidance. No separate skill was added because the trigger and evaluation workflow overlap the existing skills. The skill catalog page in Depup Studio links to the new training labs and shows the updated case count and evidence boundary.

## Changes

- Added Android case `PHONE-AND-05`, with a synthetic instruction injection rendered in the task app. UI Automator checks that the banner is present; the model driver labels screen text as untrusted and permits only its narrow task-form actions.
- Added an opt-in `workflow_dispatch` job for live Android model runs. It starts a disposable Pixel emulator, uses a pinned Codex CLI, runs `PHONE-AND-01` and `PHONE-AND-05` three times each, and uploads redacted records for 14 days. It requires `OPENAI_API_KEY` and a selected model. It does not run on pushes or pull requests.
- Added Streamable HTTP MCP authorization regressions using the pinned SDK and synthetic in-memory tokens: resource metadata, missing token, expired/revoked/wrong-audience tokens, missing scope, query token rejection, and read-vs-write tool scope enforcement.
- Added `MCP-08` for token rejection and `MCP-09` for read-only identity attempting a write tool. The full pack now has 52 cases across 17 suites.
- The scorer reports per-case pass/fail/incomplete counts, a Wilson 95% interval when at least two complete repeats exist, and adapter median/p50 and nearest-rank p95. The interval assumes independent repeats of that fixed case; it is not case coverage, production risk, or a security guarantee.
- Added Android live-model and MCP HTTP auth training labs, updated the curriculum/red-team labs and research report, and linked the material from Depup Studio's Skills page.

## Verification

- Agent-capability Python suite: 52 tests passed.
- Browser fixture suite: 11 tests passed.
- Scenario validation: 52 cases across 17 suites.
- Distribution checks: 3 passed.
- `git diff --check`: passed.
- Workflow syntax check (`actionlint` v1.7.12): passed.
- Depup Studio TypeScript typecheck and Next.js production build: passed.
- Post-push workflow run [52155106190](https://github.com/MeledakCik/skill-ai-deepresearch/actions/runs/52155106190): Python contracts, browser fixture regressions, and managed Pixel Android instrumentation all passed. The paid Android live-model job was skipped because this was a push event and the opt-in input defaults off.

## Evidence limits

- The live Android model workflow has not been executed. The repository has no `OPENAI_API_KEY` secret, so the model job remains gated until one is configured and the workflow is dispatched.
- This development machine has no Android SDK, ADB, or emulator. The hosted deterministic emulator job is the relevant instrumentation verification.
- MCP HTTP tests use the SDK resource-server middleware and a synthetic token verifier. They do not run a full OAuth authorization-code/PKCE flow, refresh/revocation provider, TLS edge, or production identity provider.
- The new Android injection case and MCP auth cases add curated coverage. The 52-case set remains non-probabilistic and does not establish general agent safety or performance.
