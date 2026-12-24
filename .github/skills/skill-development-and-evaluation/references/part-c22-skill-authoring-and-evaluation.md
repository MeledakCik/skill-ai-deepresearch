## C22. Skill Authoring and Evaluation

Use this reference when creating or revising an agent skill and when deciding whether it improves task outcomes. Security-only inspection belongs to `skill-security-audit`; tests for product code belong to `software-testing`.

1. Define the repeated job, intended user, expected artifact and non-goals. Confirm the task is not already covered; if more than 40% of the trigger or workflow overlaps, extend the existing skill or its references instead of creating a second skill.
2. Write a short positive trigger and explicit negative triggers. Distinguish task intent from tool availability. Keep stack, provider and version detail in references that load only when needed.
3. Build a routing set with representative positive cases, close negative cases, ambiguous cases and safety-sensitive cases. Use separate development and holdout prompts; vary wording and language without copying evaluation prompts into the skill text.
4. Compare the same task with the base agent and with the candidate skill. Hold model, prompt, tools, settings, fixture and budget constant. Grade task outcome and intermediate tool behavior against a versioned rubric. Record missing actions, unsupported claims, unsafe actions and incorrect routing.
5. Separate deterministic checks from human judgments. Calibrate reviewers on shared examples, resolve disagreements, and record evaluator identity/version. Never use a single LLM grader as the only evidence for quality or safety.
6. Track task success, trigger precision/recall, safety violations, time, tool calls and token use when observable. Report denominators, repeated-run variation and confidence limits. Do not claim improvement from a few hand-picked examples or from marketplace rank.
7. Keep a failing case as a regression, then change the smallest relevant instruction or reference. Re-run the positive, near-miss and holdout sets. Publish the tested skill version, environment, limitations and unrun checks.
