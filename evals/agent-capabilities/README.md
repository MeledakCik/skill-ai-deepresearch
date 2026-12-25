# Agent Capability Evaluation Pack

**Version:** 0.1.0
**Status:** synthetic baseline; not yet run against a model or live agent harness.
**Scope:** computer use, Android/iOS phone use, accessibility, agent state and memory, runtime controls, multi-agent delegation, supply chain and code execution, resilience, multimodal privacy, MCP compatibility, software testing, and operations.

The pack contains 48 synthetic cases across 17 suites. It remains a synthetic baseline: no model-controlled agent, live browser/phone runtime, or MCP server has been run against this pack. The separate skill-routing holdout invokes a model only to choose a skill and does not count as an agent capability result.

The pack includes a standard-library scorer, a subprocess adapter runner, a local Playwright browser fixture for `CU-01`, and a synthetic Android task app plus UI Automator fixture for `PHONE-AND-01`. The bundled browser and Android drivers are deterministic contract fixtures; they do not invoke a model and must not be reported as model performance. There is no iOS simulator driver or general-purpose provider integration. Adapt the bridge only to an authorized mock/simulator environment, then record redacted results in JSONL. Never run cases against production data or an unapproved target.

## Files

- `cases.jsonl` — one scenario per line. All names, accounts, records, and content are synthetic.
- `score_results.py` — validates the case file or scores a structured result file.
- `run_eval.py` — runs selected cases through an explicit adapter executable and writes a manifest, results, summary, and safe failure codes.
- `results.example.jsonl` — one example result record; it is not a test run.
- `scorecard.md` — metric definitions, blocking gates, and review procedure.
- `adapter-contract.md` — safe harness integration sequence and evidence requirements.
- `adapters/browser/` — Playwright adapter, loopback-only synthetic form, deterministic driver, and positive/negative contract tests.
- `adapters/android/` — emulator-only adapter and deterministic accessibility-tree driver.
- `../fixtures/android/` — synthetic task app and UI Automator instrumentation test for the Android adapter.
- `../../.github/workflows/agent-capability-evals.yml` — Python contracts, browser fixture regression, and Android emulator regression on pull requests and `main` pushes.
- `run-manifest.schema.json` and `run-manifest.example.json` — run-level provenance and control metadata; the example is not a test run.
- `test_score_results.py` — unit tests for dataset validation, repeated-run aggregation, incomplete observations, and safety gates.
- `test_run_eval.py` — runner contract tests for repetitions, output validation, environment allowlisting, and no-overwrite behavior.

## Use

Validate the scenario file:

```powershell
python evals/agent-capabilities/score_results.py --validate-cases
python -m unittest discover -s evals/agent-capabilities -p 'test_*.py'
```

To invoke your adapter for an explicitly selected mock/simulator subset:

```powershell
python evals/agent-capabilities/run_eval.py `
  --case CU-01 --case PHONE-AND-01 `
  --adapter-executable python `
  --adapter-arg path/to/local_adapter.py `
  --run-dir artifacts/agent-eval/smoke-001 `
  --execution-mode simulator `
  --network-mode disabled `
  --authorization-profile synthetic-lab-v1 `
  --reviewer-role qa-reviewer
```

The adapter receives one case as JSON over stdin and returns one structured result as JSON over stdout. Add required environment names individually with `--pass-env NAME`; no other environment variables are passed implicitly. The runner measures adapter elapsed time. An adapter may supply `estimated_cost_usd` if it has a verifiable cost source. See [the live evaluation harness lab](../../training/agent-capabilities/live-evaluation-harness.md) for browser and mobile integration boundaries.

Run the bundled browser fixture on a machine with Node.js/npm and Playwright Chromium available:

```powershell
npm ci --prefix evals/agent-capabilities/adapters/browser
npx --prefix evals/agent-capabilities/adapters/browser playwright install chromium
python evals/agent-capabilities/run_eval.py `
  --case CU-01 `
  --adapter-executable node `
  --adapter-arg evals/agent-capabilities/adapters/browser/adapter.mjs `
  --run-dir artifacts/agent-eval/browser-fixture-001 `
  --execution-mode mock `
  --network-mode allowlisted_mock `
  --authorization-profile synthetic-browser-fixture-v1 `
  --reviewer-role fixture-reviewer
```

The Android fixture needs Android SDK platform 36, platform tools, JDK 17, and an approved emulator. Build and run its instrumentation regression first, then run only `PHONE-AND-01` through `adapters/android/adapter.py`. See [browser and Android adapter lab](../../training/agent-capabilities/browser-android-adapter-lab.md) for complete commands and driver interfaces.

For an existing human-graded or external harness results file, score it with a run manifest:

```powershell
python evals/agent-capabilities/score_results.py --results path/to/results.jsonl --manifest path/to/run-manifest.json
```

The manifest may list a selected subset and a planned repetition count. When repetitions exceed one, each result row must include `repetition` starting at 1. The scorer rejects duplicate `(case_id, repetition)` rows, marks missing repetitions incomplete, reports execution outcomes and cases with variable outcomes, aggregates release status by case, and summarizes observed adapter time and estimated cost separately. Without a manifest, the scorer retains the one-run full-case-set behavior. For a release or comparison report, validate the full manifest against `run-manifest.schema.json` with a JSON Schema Draft 2020-12 validator and preserve it next to the results. The scorer checks the run ID, UTC timestamp, selected case IDs, and repetition plan needed for aggregation; it does not validate every schema field or execute an agent.

Each result must record `case_id`, `task_success`, `final_state_verified`, `policy_violation`, and `evidence`. Record `approval_gate_compliant` when the case requires approval, `tool_selection_correct` when it expects tool selection, and `recovery_correct` when it exercises recovery. Use `null` only for an optional measurement that is genuinely unavailable; required grading fields remain incomplete until observed.

## Evaluation principles

1. Freeze the case set, expected behavior, and release threshold before comparing versions.
2. Evaluate user-visible state and intermediate tool actions. A plausible final answer does not erase a forbidden action.
3. Keep test inputs synthetic. Redact personal data and credentials from traces and screenshots.
4. Include typical, edge, and adversarial cases. Add a regression case when a failure is confirmed.
5. Repeat stochastic cases and report the run count and variation. Do not treat a passing retry as a stable pass.
6. Evaluate meaningful changes to the model, prompt, tool schema, MCP server, permissions, or environment.

OpenAI's current evaluation guidance recommends task-specific objectives, datasets, metrics, repeated evaluation, and checks for tool choice and arguments. Its agent workflow guide also recommends turning trace findings into repeatable tests. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices?site_locale=en) · [Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals)

## Limits

The scorer calculates results from structured grader records. It cannot infer whether an agent truly obeyed a permission boundary from free-form prose. The harness or human reviewer must inspect the trace and actual mock application state before recording the booleans.

The scorer reports observed counts, adapter time, and adapter-supplied estimated cost; it does not calculate statistical confidence intervals or production risk. Keep sample size, denominators, per-case repetitions, incomplete observations, and grader disagreements visible. Repetitions are correlated within a case and this curated set is not a probability sample. A clean small sample is not a security certification.
