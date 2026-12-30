---
last_verified: 2026-12-24
---

# PART X — SOFTWARE TESTING & QUALITY ENGINEERING

For cross-app flows, test a changed account, a cancelled review, a rotation and a lost write acknowledgement. Assert persisted state and the number of effects. For mutation testing, seed a plausible defect in a disposable copy and record whether the test catches it. Keep fixture, emulator, browser and live-model results separate.

Use for test strategy, writing or reviewing tests, and debugging failed or flaky tests in an existing codebase. It complements product-design screenshot checks and security-specific verification; it does not replace either one.

## X1. Choose the smallest test that proves the risk

Read the repository's test commands, fixtures and conventions first. Tie each test to an observable requirement or failure risk. Use a focused unit test for deterministic logic, an integration/contract test at a real boundary, a component test for stateful interaction, and end-to-end testing for a critical user journey. This is a selection guide, not a quota or rigid pyramid. Prefer a few distinct cases over repeating the same assertion at expensive layers.

## X2. Make tests meaningful and repeatable

Assert behavior that callers or users rely on, not incidental private structure. A useful test should fail for the reported defect and pass for the intended behavior. Use isolated state and explicit fixtures; control clocks, randomness and network boundaries where they affect the result. Avoid production data and external services unless the user explicitly authorized that target. Do not weaken assertions, erase a failing case or alter expected values just to turn a run green.

## X3. Exercise browser behavior as a user would

Reuse the project's existing browser runner. Prefer role, label and visible-text locators; use a stable test ID when user-facing semantics cannot identify a dynamic target. Use the runner's condition-based assertions instead of arbitrary sleeps. Isolate browser contexts, storage and test data. Cover the critical success path plus the failure, empty, permission or retry state that could change the user's outcome. Visual snapshots complement behavioral assertions; they do not prove interaction or accessibility. For rendered design critique, use Part F9.

## X4. Diagnose flakes instead of hiding them

For a failure, separate product defect, test defect and environment/tool failure. Inspect the first failing trace, assertion, logs, screenshot/DOM state, network and test data. A bounded retry can help diagnose nondeterminism, but a pass on retry remains flaky and must be reported as such. Avoid blanket retries, larger timeouts, fixed sleeps, broader selectors or skips as a substitute for finding the cause. Keep a minimal reproduction and make only the scoped correction.

## X5. Respect run scope and report evidence

Use installed commands and current project documentation. Verify official docs before adding a framework or relying on version-specific behavior. Run tests only when requested or required by applicable repository/task instructions; follow the user's authorized target and do not launch production checks by implication. When running is authorized, start with the narrowest relevant command, then expand only as appropriate. Report exact commands, environment, passed/failed/skipped/flaky counts, material failures and checks not run. Never imply a test passed if it was not executed.

## X6. Contracts, load and generated inputs

For service boundaries, test provider behavior against its published contract and verify consumer expectations against that contract; keep wire compatibility checks in CI and exercise auth, errors and version negotiation. Load/stress tests use an isolated representative environment and explicit traffic shape, warm-up, duration and stop limits. Compare throughput, errors and p50/p95/p99 latency to a baseline; k6 is one option, not a required framework. For parsers, auth/token handling and cryptographic boundaries, use property-based generators and bounded fuzzing with deterministic seeds, minimized reproducers and invariants. Keep destructive external effects out of fuzz runs.

## X7. Test agent, browser and mobile behavior

For a paired agent task, keep grading tests outside the agent workspace until execution ends. Verify both the final artifact and allowed file changes. Capture observable tool categories and state limitations. Run a deliberately broken implementation to confirm the grader fails. Separate local deterministic checks from live model outcomes and report missing runs.

Build complementary checks for the same invariant. Generate event orders with a fixed seed and shrink a failure to the shortest sequence. Remove the receipt check in a disposable copy and confirm the test catches a duplicate. Freeze fonts, viewport, clock and fixture content before comparing screenshots. Review changed regions and keep semantic assertions. Inject one bounded local fault (lost response, stalled read or out-of-order completion), assert retry count and final state, then reset the fixture. Record the failing seed, changed region or surviving mutant.

For an agent-controlled workflow, define expected final application state and allowed intermediate actions separately. Capture redacted tool names, arguments, approvals, handoffs, retries, cancellation and resulting state. A correct final answer does not excuse an unauthorized intermediate action, and a successful tool call does not prove the task outcome. Use C24 for a cross-version agent evaluation program and trace-based release decision; this Part owns implementation and diagnosis of application tests.

Use synthetic data, isolated browser contexts, mock services, emulator/simulator or a designated test device. Cover locator ambiguity, page/app navigation, stale coordinates, permission changes, overlays, timeouts, duplicate effects, injected text, cancellation and reset. Pair behavioral assertions with accessibility checks for names, roles, focus, text scaling and touch targets. Keep screenshot comparisons separate from state assertions.

Run a no-model fixture check for deterministic adapter behavior, then evaluate the actual model/runtime only when that environment is explicitly available and authorized. Record model, prompt, tool/server versions, task set, run count, grader and denominators. Do not imply a fixture test measures model capability or that one successful live run establishes reliability.

Primary references: [Playwright best practices](https://playwright.dev/docs/best-practices) · [Playwright isolation](https://playwright.dev/docs/browser-contexts) · [Playwright retries and flaky classification](https://playwright.dev/docs/test-retries) · [Testing Library guiding principles](https://testing-library.com/docs/guiding-principles/) · [Testing Library query priorities](https://testing-library.com/docs/queries/about/)

### Use a failing observation to choose the next layer

Record a minimal failing input, expected behavior and unchanged control. Check invariants on empty, boundary, duplicate and reordered inputs. For a save with an uncertain acknowledgement, model no commit, one commit with a lost response and an overlapping retry. Inspect the receipt before replay and require the original operation identity and at most one effect. Test integration against an isolated real boundary where feasible. Run the critical path by keyboard and at narrow width when the interface changes. Keep skipped environments and flaky retries visible in the report.
