---
last_verified: 2026-12-24
---

## C11. Release Engineering

Own preparation and verification of releasable artifacts. Product scope belongs to `product-discovery-and-specs`; infrastructure rollout belongs to `infrastructure-iac`.

1. Keep the commit set intentional. Review the diff, run required checks, identify generated files and inspect the final artifact according to repository source-of-truth rules.
2. Apply semantic versioning only when the project has a compatibility contract. Draft changelog from user-visible changes and known limits; do not claim absent checks or fixes.
3. Review behavior, security, tests, migrations, accessibility, docs and rollback. Do not bypass failed required gates.
4. Build once where possible; record source revision and artifact identity. Verify platform manifests, signatures and checksums. Keep credentials outside artifacts/logs and follow required SBOM/provenance policy.
5. Set stop conditions and recovery before rollout. Verify critical paths, compatibility and telemetry against a baseline. Distinguish code rollback from data rollback.
