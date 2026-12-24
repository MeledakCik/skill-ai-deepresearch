---
last_verified: 2026-12-24
---

## C16. Networking and Edge Reference

This on-demand reference serves `application-security`, `infrastructure-iac` and `performance-and-cost-engineering`; use the owning skill for the main outcome and load this for DNS, TLS, CDN, proxy or edge paths.

- Trace DNS, TLS, proxy/CDN/WAF, load balancer, service and downstream hops. Record region, protocol, reuse, timeout and retry boundaries before diagnosing latency.
- Treat DNS TTL, CDN cache keys, origin headers and purge behavior as correctness controls. Check authorization-sensitive cache isolation and bound body sizes at ingress.
- Verify TLS/mTLS identity, chain, expiry, rotation and trust propagation. Never fix certificate errors by disabling verification; keep private keys in an approved store.
- Check forwarded host/proto/IP trust, request normalization and consistent limits at proxy/edge. CORS is a browser read policy, not API authentication. Test CSP and security headers on relevant flows.
- Compare HTTP/2 or HTTP/3 against actual clients/networks. Use traces where available; do not infer network fault from app latency alone.

Verify current standards and vendor behavior for the selected deployment.
