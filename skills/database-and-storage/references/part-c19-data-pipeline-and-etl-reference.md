## C19. Data Pipeline and ETL Reference

Attached to `database-and-storage` and `research-data-analysis` for data movement and quality.

Define source authority, record grain, schema, ordering, late-arrival behavior, retention and consumers before choosing batch, micro-batch or stream. Make units idempotent with stable IDs/checkpoints/merge keys; define deduplication, replay, backfill and poison-record handling. Do not claim exactly-once without naming and testing the transactional boundary. Validate schema, required fields, units, references, freshness, volume and distribution; quarantine bad records with lineage. Backfill bounded resumable partitions, compare counts and aggregates, and record cutover/rollback boundaries. Reprocessing must not duplicate external effects. Publish transformation version, run ID, offsets/watermarks and quality results; propagate minimization and deletion rules.
