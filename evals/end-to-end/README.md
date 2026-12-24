# End-to-end scenarios: with and without the skills

`scenarios.jsonl` holds four tasks that cross several skills. All data in them is invented.

1. Run every scenario twice in fresh sessions with the same model, effort and tools: once with the skill pack, once without. Give the agent `prompt` and `fixture` only. Keep `checks` hidden.
2. Remove version labels and grade the answers in random order. Mark each check pass or fail and quote the sentence that decides it.
3. A failed critical check fails the scenario, however good the rest is.
4. Repeat at least three times before comparing. Report counts such as 2/3, plus tokens and time. Four scenarios cannot support a general quality claim.
5. Copy each real failure to `../regressions/cases.jsonl`.

Save results in `runs/<date>-<model>-<version>.md`. No result is recorded for 17.36.0 yet.
