---
last_verified: 2026-12-24
---

## C12. Performance and Cost Engineering

Optimize measured user/service outcomes and unit economics. Runtime diagnosis belongs to `debugging-and-observability`; LLM context cost to `token-efficiency`; cloud provisioning to `infrastructure-iac`.

1. Set objective, workload, device/region, data size and baseline. Measure distributions and tails, not the single best run. Use production traces only when authorized and scrubbed.
2. Locate the bottleneck before choosing a lever: transfer/bundle, cold start, CPU, memory, database, network, serialization, cache or queue. Compare cold and warm paths. Use real-user Core Web Vitals p75 when available and label lab substitutes.
3. Test client, edge/CDN, service and store caches for ownership, invalidation and staleness. A better median is not a win if tails, errors or correctness regress.
4. Estimate unit cost from compute, storage, egress and API calls. State currency, window, assumptions and checked date; show cost per meaningful unit and sensitivity to load/retries.
5. Compare the smallest safe optimization with its complexity and rollback cost. Re-run the same workload and report uncertainty and regressions. Do not transfer a microbenchmark to production without a workload match.

Prices, quotas and provider billing rules are volatile; verify first-party pricing before estimates.
