# Regression corpus format

Create one directory per minimized, reproducible failure, such as `SR-2026-001/`:

- `case.json`: case ID, source/evidence origin, capture date, affected skill/version, expected and observed route, failure class, privacy review and redaction status.
- `prompt.md`: the minimum prompt and synthetic or authorized fixture needed to reproduce the failure.
- `rubric.json`: observable pass conditions, forbidden outcomes and severity; include the adjacent skill that must not activate when relevant.
- `run.json`: model/harness/version, skill set, settings, tool permissions, run date, output artifact paths and reviewer decision.
- `with-skill.md` and `without-skill.md`: paired outputs when the failure concerns the skill's effect; label missing comparisons as not run.

Keep original restricted evidence outside Git. Link to an access-controlled record only when authorized. Redact secrets and personal data, minimize quoted material, and never use a real incident artifact as an executable fixture. A regression entry is not “fixed” until its rubric is rerun in the intended harness and the observed result is recorded.

`case.template.json` provides a starting record. Add only fields needed to reproduce and review that failure.
