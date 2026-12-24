## C18. Refactoring and Legacy-Code Reference

Attached to `software-testing` and `project-scaffolding`; it shares their behavior-preservation and quality-rail work.

Map entry points, contracts, dependencies and data ownership first. Check dynamic/reflection/plugin paths before declaring code dead. Add characterization tests for observable behavior and important errors before restructuring; label known defects instead of silently freezing them as requirements. Refactor through small reversible seams. A strangler route needs ownership, routing, parity checks, compatible data and a retirement condition. Run codemods/AST rewrites with preview, file allowlist, idempotency check and before/after diff in a disposable branch/worktree. Verify behavior, performance-sensitive paths and recovery. Report residual legacy paths and measured change, not “cleaner” as an unsupported result.
