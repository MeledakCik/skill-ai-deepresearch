---
last_verified: 2026-12-24
---

## C7. Database and Storage Engineering

Own data models, query behavior, migrations, application caches and restore correctness. Cloud provisioning belongs to `infrastructure-iac`, cross-platform data transitions to `platform-migration`, and batch/stream ingestion to C19.

1. Define entities, ownership, tenant boundaries, lifecycle and invariants before choosing tables. Normalize to prevent update anomalies; denormalize only for a measured access path with a refresh or repair rule. Put uniqueness, foreign-key, check and not-null constraints at the authoritative store where feasible.
2. Derive indexes from real filters, joins, sort order and selectivity. For composite indexes verify left-prefix and ordering behavior; consider covering indexes only when read gains exceed write, storage and maintenance cost. Inspect representative `EXPLAIN` plans and cardinalities.
3. Prevent N+1 reads with joins, bounded batch fetches or prefetching. Set query-count and latency budgets. Watch overfetch, unbounded lists, lock waits and transaction scope.
4. Use compatible expand/deploy/backfill/verify/switch/contract migrations. Backfill in observable batches and account for lock/write amplification. Rollback must account for data already written in the new shape.
5. Treat caches as derived copies. Define key ownership, tenant separation, TTL, invalidation and acceptable staleness. Bound stampedes; cache loss must not become data loss.
6. Verify backups by restoring to an isolated target and checking constraints, counts, aggregates and application reads. Report measured recovery point and time objectives; backup completion alone is not restore evidence.

Examples include PostgreSQL, SQLite/Turso and Redis/Upstash. Verify installed client documentation before using version-specific behavior. [PostgreSQL documentation](https://www.postgresql.org/docs/) · [Android offline-first data layer](https://developer.android.com/topic/architecture/data-layer/offline-first)
