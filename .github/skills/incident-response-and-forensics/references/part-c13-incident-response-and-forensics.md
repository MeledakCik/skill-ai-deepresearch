## C13. Incident Response and Forensics

Handle suspected security incidents and preserve evidence. Preventive review belongs to `application-security`; ordinary defect diagnosis to `debugging-and-observability`.

1. Establish authority, scope, time source and affected assets. Preserve originals and metadata; record collector, timestamp, hash and transfers. Do not delete or overwrite evidence before an authorized preservation decision.
2. Separate observations, hypotheses and unknowns. Extract candidate indicators with provenance and confidence; a shared IP or hash alone is not attribution.
3. Contain with the narrowest authorized reversible action. Record approver, side effects and verification. Keep a recovery path.
4. Analyze APKs, binaries and documents statically first in an isolated disposable sandbox with networking disabled by default. Never execute suspicious material on a workstation or production device. Dynamic analysis needs an approved lab, snapshots, limits and egress plan.
5. Eradicate after understanding entry path. Recover from trusted images, rotate exposed credentials through their owners and validate backups. Keep chain-of-custody and timeline.
6. Report impact, timeline, evidence gaps, recovery state and owned corrective actions. Preserve uncertainty and retention/legal holds.
