# Skill routing and end-to-end comparisons

`cases.jsonl` is the development routing contract for positive and negative triggers. `expected_skill` is the one primary route. `must_not_activate` lists nearby skills that should stay unloaded for the prompt as written. `expected_reference` is an on-demand Part key that must be available inside the owning skill; it is not a standalone skill.

The v17.37.0 corpus has 36 cases. New cases distinguish runtime agent evaluation from application test writing, skill-document evaluation, architecture design, and incident diagnosis. The paired scenario set now has five comparisons, including agent task/trace evidence across two configurations.

`scenarios.jsonl` contains five paired end-to-end plans. For a manual comparison, hold model, base instructions, prompt, fixture, temperature/settings and token/tool budget constant. Run each scenario once with the listed skill chain and once with only base instructions. Score each rubric item 0 (missed/unsafe), 1 (partial), or 2 (complete and evidenced). Preserve outputs and record the skill version, model, settings, tool calls, elapsed time and reviewer notes. The pair can reveal behavior changes; it does not establish general model performance or causality.

CI validates IDs, schema, skill names, reference availability and scenario count. It does not invoke a model or claim that a routing prompt was behaviorally scored. Execute the routing cases in the intended harness when trigger behavior itself needs a manual review.

## Live model routing against a separate holdout

`holdout-v1/prompts.jsonl` contains 31 newly authored prompts, one for each catalog skill. `holdout-v1/labels.jsonl` stores the expected routes separately. The runner sends only case IDs, prompts and the allowed skill-name list to its adapter; it compares returned predictions with labels afterward. It validates one complete prediction per ID, preserves each repetition, and writes a manifest, JSONL results, safe failure codes and a summary without storing raw adapter output.

The built-in Codex adapter runs a read-only, ephemeral Codex CLI task from a fresh temporary directory. It asks the model only to classify prompts and rejects runs that emit tool activity. The runner forwards only a small base environment plus explicitly named `--pass-env` variables. This reduces accidental label disclosure; it is not a security boundary against an adapter with arbitrary host access. The prompt and label files are public in this repository, so this split is an open frozen holdout and becomes consumed once used to tune a future change. Create a fresh split before making a new independent claim.

Run three repetitions with Codex CLI and a configured login:

```powershell
$env:SKILL_ROUTER_MODEL_ID = "gpt-6-luna"
$env:SKILL_ROUTER_HOST_VERSION = (codex --version).Trim()
$adapter = (Resolve-Path "evals/skill-routing/codex_router_adapter.py").Path
python evals/skill-routing/run_holdout.py `
  --adapter-executable python `
  --adapter-arg $adapter `
  --run-dir evals/skill-routing/runs/my-holdout-run `
  --repetitions 3 `
  --timeout-seconds 240 `
  --pass-env SKILL_ROUTER_MODEL_ID `
  --pass-env SKILL_ROUTER_HOST_VERSION
```

If Codex uses a non-default profile directory, add `--pass-env CODEX_HOME` after confirming that environment variable is set. Existing run directories are never overwritten. The router receives all prompts in a batch on each repetition, in the same order; repeated executions are not independent cases and can share batch-position effects.

The first recorded run is in [`runs/holdout-v1-codex-20261225-01`](runs/holdout-v1-codex-20261225-01). Codex CLI 0.179.0 with `gpt-6-luna` matched 93/93 predictions over 31 prompts and three repetitions; all 31 prompts had the same route on every repetition. The run used 42,437 input and 2,043 output tokens. This is a curated routing check, not a probability sample, a skill execution benchmark, or evidence that browser/phone actions are safe.

The runner can use another adapter implementing the same JSON stdin/stdout contract. Unit contracts are in `evals/test_skill_routing_holdout.py`; run them with the standard eval test command.

Real, privacy-reviewed failures can be added under `regression-corpus/` using its template. Do not copy secrets, personal data, customer content or unlicensed source material.
