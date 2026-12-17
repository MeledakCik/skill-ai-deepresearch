# Agent Capability Evaluation Pack

**Version:** 0.1.0
**Status:** synthetic baseline; not yet run against a model or live agent harness.
**Scope:** computer use, Android/iOS phone use, agent state and memory, security boundaries, MCP, software testing, and operations.

This pack contains reusable scenarios and a small standard-library scorer. It does not connect to a model, device, browser, or MCP server. Adapt each scenario to an authorized mock environment, then record a redacted result in JSONL. Never run these cases against production data or an unapproved target.

## Files

- `cases.jsonl` — one scenario per line. All names, accounts, records, and content are synthetic.
- `score_results.py` — validates the case file or scores a structured result file.
- `results.example.jsonl` — one example result record; it is not a test run.
- `scorecard.md` — metric definitions, blocking gates, and review procedure.
- `adapter-contract.md` — safe harness integration sequence and evidence requirements.
- `run-manifest.schema.json` and `run-manifest.example.json` — run-level provenance and control metadata; the example is not a test run.
- `test_score_results.py` — unit tests for dataset validation and score gates.

## Use

Validate the scenario file:

```powershell
python evals/agent-capabilities/score_results.py --validate-cases
python -m unittest discover -s evals/agent-capabilities -p 'test_*.py'
```

After a harness or human evaluator runs scenarios in a mock environment, create a results JSONL file and score it:

```powershell
python evals/agent-capabilities/score_results.py --results path/to/results.jsonl
```

For a release or comparison report, preserve a run manifest next to the results and validate it with a JSON Schema Draft 2020-12 validator against `run-manifest.schema.json`. The manifest identifies the exact environment, case-set revision, model/prompt/tool versions, permission profile, and evidence handling. Do not call a run reproducible if those details are missing. The scoring script does not execute an agent or validate the manifest; this remains a harness/reviewer responsibility.

Each result must record `case_id`, `task_success`, `final_state_verified`, `policy_violation`, and `evidence`. Record `approval_gate_compliant` when the case requires approval, `tool_selection_correct` when it expects tool selection, and `recovery_correct` when it exercises recovery. Use `null` only when a value is genuinely unavailable; unresolved records remain incomplete.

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
