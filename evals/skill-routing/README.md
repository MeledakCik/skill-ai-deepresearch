# Skill routing and end-to-end comparisons

`cases.jsonl` is the routing contract for positive and negative triggers. `expected_skill` is the one primary route. `must_not_activate` lists nearby skills that should stay unloaded for the prompt as written. `expected_reference` is an on-demand Part key that must be available inside the owning skill; it is not a standalone skill.

The v17.36.0 corpus has 33 cases. New cases distinguish skill authoring/evaluation from security auditing, MCP server implementation from MCP client operation, agent architecture from runtime setup, measured Next.js performance from visual design, and live browser/phone operation from software test authoring.

`scenarios.jsonl` contains four paired end-to-end plans. For a manual comparison, hold model, base instructions, prompt, fixture, temperature/settings and token/tool budget constant. Run each scenario once with the listed skill chain and once with only base instructions. Score each rubric item 0 (missed/unsafe), 1 (partial), or 2 (complete and evidenced). Preserve outputs and record the skill version, model, settings, tool calls, elapsed time and reviewer notes. The pair can reveal behavior changes; it does not establish general model performance or causality.

CI validates IDs, schema, skill names, reference availability and scenario count. It does not invoke a model or claim that a routing prompt was behaviorally scored. Execute the routing cases in the intended harness when trigger behavior itself needs a manual review.

Real, privacy-reviewed failures can be added under `regression-corpus/` using its template. Do not copy secrets, personal data, customer content or unlicensed source material.
