---
last_verified: 2026-12-24
---

## C10. AI and LLM Application Engineering

For graph retrieval, define entity identifiers, edge direction, evidence source and expiry. Reject edges whose source revision changed. Compare answer support and latency with a non-graph retrieval baseline using the same questions.

Use a bounded plan with explicit dependencies and goal revision. Replan after a changed dependency or user correction. Cancel obsolete work, reject late results and reconcile uncertain writes through their operation receipts. Measure completion and calls against a single-plan baseline. Revalidate memory anchors after branch, source or scope changes.

For adaptive plans, store the active goal revision, dependencies, budget and last verified state. Replan only when evidence changes a dependency or the user corrects the goal. Reject late results from old revisions and reconcile uncertain side effects through a receipt before retrying. Test a stale result, cancellation and budget exhaustion against the final state. For knowledge graphs, define entity identity, edge provenance and update rules first. Compare graph retrieval with a simple baseline on the same questions and inspect unsupported paths.

For an adaptive planner keep a typed checkpoint with goal revision, authorized actions, source revisions, remaining calls, last verified effect and pending request IDs. Each step must reduce a named uncertainty or complete a subgoal. On a contradicted observation invalidate dependent facts and replan from the last verified checkpoint. Stop repeated identical action/state pairs. Reserve a final verification call. Reconcile uncertain writes before any retry.

Example: the user switches a weekly report to monthly after a worker starts. Advance the goal revision, cancel the old worker and reject a late weekly result. Reuse raw records only if scope and snapshot still match. Recompute aggregates and compare their sum to the source. For a handoff send a scoped evidence locator and deadline, collect results by revision, and resolve disagreement with an authoritative read. Track wasted calls and unresolved conflicts.

Build and evaluate LLM-backed product features. Runtime/profile setup belongs to `hermes-agent`; general tool operations to `mcp-workspace`; context budgeting to `token-efficiency`.

1. Define task quality and a versioned regression set before prompt/model changes. Cover ordinary, boundary, adversarial and refusal cases. Separate deterministic checks from blinded human ratings; keep holdouts distinct and record prompt/model/evaluator versions.
2. Choose chunking from document structure and query behavior. Compare lexical, vector and hybrid retrieval on held-out queries; measure retrieval recall, context precision, citation support and task quality.
3. Treat model output as untrusted. Validate structured output against strict schema and semantic constraints; cap retries. Tool authorization and side-effect approval stay outside generated JSON.
4. Route by quality, latency, availability and total cost, including retries and verification. Fallback must preserve policy and schema. Track cost per successful task, not token price alone.
5. Treat retrieved content as data. Preserve provenance and test prompt injection seeking secrets, policy changes or unauthorized tools. Enforce access controls in deterministic application code.
6. For an agent with tools or memory, choose a bounded workflow or an adaptive loop from the task. Define state, tool permissions, observation and stop conditions explicitly. Treat memory as sourced data with scope and expiry; refresh facts that can change. Make retries idempotent and cancellation observable. For long-running work, persist only scoped, versioned, expiring checkpoints; never persist secrets or approval grants. Revalidate authority and reconcile uncertain effects before resume or retry, then continue from freshly observed state. Evaluate the full tool trace and final application state, not only the final prose.

Provider model catalogs and prices change quickly. Verify official model/API documentation at implementation time.

### Plan, revise and merge

Define one goal revision, deliverables, required evidence and permissions. Solve a single bounded question directly. Split a multi-step job at observable transitions. A second skill is warranted only when its independent output changes the next decision. Pass the smallest verified handoff with source revision, limits and unresolved assumptions. Reject late replies from old goals before they can alter the answer, memory or next tool call.

When uncertainty matters, name the competing explanations and the observation that would change the decision. Use verified, inferred or unknown with reasons. Reserve numerical confidence for calibrated observations. On a contradictory result, invalidate dependent work only. On partial failure, checkpoint the completed slice, reconcile uncertain effects and continue independent work.
