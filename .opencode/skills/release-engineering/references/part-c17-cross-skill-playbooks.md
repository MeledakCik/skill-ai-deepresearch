## C17. Cross-Skill Playbooks

For recurring automation, map the trigger, authorized target, idempotency key, durable receipt and recovery path. Route existing tool operation to Z1/Z4 and a new server to C23. Test a duplicate event and a changed destination before expanding the workflow.

For recurring workflow automation, start with an event, authorized action, durable receipt and recovery path. Route existing tool operation to MCP workspace, implementation of the server to MCP server development, and application tests to software testing. Add an automation-specific skill only when its recurring workflow and exclusions cannot be covered by those references.

Chain only skills needed for an outcome. Handoffs carry goal, decisions, evidence, artifact path, unresolved risk and next acceptance check; receiving skills verify inherited context.

1. **Release a feature:** `product-discovery-and-specs` defines scope/acceptance → `database-and-storage` defines invariants/migration → `api-backend-architecture` fixes contracts/failure semantics → `software-testing` runs risk-based checks → `release-engineering` verifies artifact, notes, rollout and recovery. Stop on unresolved data/contract decisions.
2. **Full security review:** `application-security` maps assets/abuse paths → networking-and-edge reference (C16) checks exposure and transport/cache → `infrastructure-iac` checks identity/policy/deployment/recovery → `incident-response-and-forensics` prepares evidence, containment and recovery. Use authorized targets only; this grants no production probe permission.
3. **Research to paper/thesis:** `deep-research-council` establishes sourced claims/uncertainty → `research-data-analysis` validates design/data/calculation → `academic-writing` maps claims to chapters/citations → `natural-writing` edits audience/voice without changing evidence. Recheck claims after prose edits.
