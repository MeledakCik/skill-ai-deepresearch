# Regression corpus

One line in `cases.jsonl` for each failure seen in real use. The file starts empty: do not fill it with imagined failures.

| Field | Content |
|:---|:---|
| `id` | `REG-` and a number |
| `date`, `version` | When it was seen (YYYY-MM-DD) and the skill pack version |
| `kind` | `wrong-trigger`, `missed-trigger`, `wrong-output`, `unsafe-action` or `distribution` |
| `skill` | Skill that failed or should have loaded |
| `prompt` | Smallest prompt that shows it, without names, secrets or customer data |
| `observed`, `expected` | What happened and what should have happened |
| `check` | How to tell pass from fail |
| `fixed_in` | Version with the fix, or `null` |

For a trigger failure also add the prompt to `../trigger-tests.md`. Rerun open and fixed cases before a release. `python -B -m unittest evals.test_skill_catalog` checks the format.
