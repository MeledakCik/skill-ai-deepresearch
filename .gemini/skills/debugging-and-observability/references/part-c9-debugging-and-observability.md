---
last_verified: 2026-12-24
---

## C9. Debugging and Observability

Diagnose runtime defects and service behavior. Test design and flaky-test triage belong to `software-testing`; cloud monitoring deployment belongs to `infrastructure-iac`.

1. Reproduce the symptom, define the affected path and time window, then list competing hypotheses with an observation that could falsify each. Start with the smallest read-only evidence set.
2. Correlate structured logs, metrics and traces with operation IDs. Keep dimensions bounded; exclude credentials, personal data and payloads. Propagate trace context and disclose sampling gaps.
3. Profile before optimizing. Compare CPU, heap/allocation, I/O, lock contention and queueing against a known workload. For leaks find retained objects and lifecycle; for races inspect shared state, ordering and cancellation. A stack trace is a lead, not proof of root cause.
4. Fix the smallest causal layer and verify the symptom plus a neighboring invariant. Separate mitigation from permanent correction. Report environment, baseline, measurement and unchecked paths.
5. A blameless postmortem records impact, duration, timeline, contributing conditions, detection, effective responses and owned actions with due dates and observable success criteria.

Use OpenTelemetry concepts for traces, metrics and logs; verify current SDK/exporter behavior before instrumentation. [OpenTelemetry documentation](https://opentelemetry.io/docs/)
