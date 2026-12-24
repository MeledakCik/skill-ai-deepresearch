## C14. Technical Documentation and ADR

Use for ADRs, RFCs, architecture diagrams, runbooks and engineering onboarding in new or existing repositories. Academic argument belongs to `academic-writing`; prose/style editing belongs to `natural-writing`; greenfield repo setup belongs to `project-scaffolding`.

- An ADR states context, decision, alternatives, consequences, status, owner, date and evidence that would reopen it.
- An RFC states goals/non-goals, design, interfaces/data, failure modes, security/privacy, rollout, alternatives and open questions. Invite affected owners before treating a proposal as settled.
- Use C4 or Mermaid to answer a reader's question. Name trust boundaries and data ownership; check labels against current code.
- A runbook starts with symptoms and safe read-only checks, then bounded mitigation, approval gates, recovery and escalation. Test commands outside production and date volatile facts.
- Onboarding docs give a clean-clone path, supported toolchain, secret-free configuration, working slice and verifiable checks. Link to canonical rules instead of copying them.
- Update docs with behavior. Search stale paths, flags, screenshots, versions and conflicting examples. Academic prose belongs to `academic-writing`; style editing to `natural-writing`.
