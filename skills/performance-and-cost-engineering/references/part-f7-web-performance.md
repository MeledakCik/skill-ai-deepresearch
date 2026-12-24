---
last_verified: 2026-12-24
---

## F7. Web Performance (Measured, Not Claimed)

**Core Web Vitals "good" thresholds (75th percentile of real users):** LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1.

| Lever | Practice |
|:---|:---|
| LCP | Hero image preloaded or `fetchpriority="high"`, sized, modern format (AVIF/WebP), served from CDN; no client-side-only rendering of the hero |
| CLS | Explicit `width`/`height` or `aspect-ratio` on media; reserve space for ads/embeds; `font-display: swap` + `size-adjust` fallback metrics |
| INP | Keep main-thread tasks <50 ms; split long tasks; defer non-critical JS; avoid heavy hydration of static content (islands / server components) |
| Fonts | Subset, self-host, 1-2 families, `woff2`, preload only the one used above the fold |
| JS budget | Ship the minimum; audit bundles; remove unused libraries (date libs, icon packs imported whole) |
| Images | `srcset` + `sizes`, lazy-load below fold (`loading="lazy"`), never lazy-load the LCP image |
| CSS | Critical CSS inline for above-the-fold; avoid giant utility bundles without purge |
| Caching | Immutable hashed assets with long cache; HTML short cache; CDN edge |

Measure with field data (CrUX / RUM) when available, lab data (Lighthouse, WebPageTest) otherwise. Report the numbers, device class and network profile.

Keep LCP, INP and CLS measured at the 75th percentile; name the source, population, device and time window. Do not combine lab scores with field thresholds. Use container queries when component layout depends on its available slot rather than the viewport; test nested and narrow slots, zoom/reflow, and fallback behavior. [Core Web Vitals](https://web.dev/articles/vitals) · [CSS container queries](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_containment/Container_queries)
