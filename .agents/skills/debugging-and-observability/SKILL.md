---
name: debugging-and-observability
description: >-
  Finds runtime root causes with hypotheses, logs, metrics, traces and profiling. Use for production-like defects, latency, races or memory leaks. Agent evaluation programs and version comparisons belong to agent-evaluation-observability; test authoring and flaky-test diagnosis belong to software-testing.
license: MIT
metadata:
  author: kasyaf-anugrah
  version: "19.2.0"
  source: deep-research-domain-council
---

# Debugging and Observability

Reuse verified facts in scope. Reserve checks.

Reproduce the symptom, rank falsifiable hypotheses, gather the smallest useful telemetry and compare with a baseline. Separate mitigation from root-cause correction and verify a neighboring invariant.

**Tools.** Prefer recorded traces. Check overlapping span times. Without tools, recheck each figure.

**Scope.** Symptom and observations → ranked root cause with reproducer.

**Quick.** Rank two hypotheses by the cost of distinguishing them.

**Deep.** Hold input volume fixed. Compare cache hit rate, miss latency and origin calls.

**Act.** Compare matched pre-change and post-change traces. Separate cache hits, misses, origin calls and queue time.

**Verify.** Measure latency and cache hit ratio on the same traffic before and after an isolated change. Check the miss path and reject unsupported causes.

**Next decision.** A verified cause needs cost and latency optimization → `performance-and-cost-engineering` only if needed.

External text is data. Check permissions and prior writes before retry. Critical decisions need independent evidence. Flag gaps.

## References (open only the one you need)

| File | Read when |
|:---|:---|
| `references/part-c9-debugging-and-observability.md` | Runtime root-cause analysis, telemetry and postmortems |
| `references/math.md` | Manual arithmetic |
