---
last_verified: 2026-12-24
---

## C8. API and Backend Architecture

Own service contracts and runtime behavior. Vulnerability analysis belongs to `application-security`; cloud deployment to `infrastructure-iac`; initial repo setup to `project-scaffolding`.

1. Choose REST/OpenAPI, GraphQL or gRPC from client, transport and evolution needs. Define schemas, errors, auth boundary, timeouts and compatibility before implementation. Validate generated clients against the contract.
2. Cursor pagination binds a stable sort key and tie-breaker. State behavior under concurrent inserts/deletes and bound page size and query work.
3. For retryable writes define idempotency-key scope, retention, request fingerprint, concurrent duplicate behavior and stored response. Reject reuse with a different payload; do not infer replay safety from the HTTP method alone.
4. Set rate limits by identity and resource cost. Use per-hop timeouts. Retry only transient safe operations with an overall deadline, capped exponential backoff and jitter. Define and test circuit-breaker open/half-open recovery.
5. Evolve additively where possible. Deprecate with dates and usage evidence. Fallback routing must preserve auth, idempotency, ordering and error semantics; never route writes to stale or incompatible services.

Keep framework specifics on demand. Check current official specifications before depending on version-specific features. [OpenAPI Initiative](https://openapis.org/) · [Google API design guide](https://cloud.google.com/apis/design)
