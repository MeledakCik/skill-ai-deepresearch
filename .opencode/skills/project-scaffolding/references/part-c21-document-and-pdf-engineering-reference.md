---
last_verified: 2026-12-24
---

## C21. Document and PDF Engineering Reference

Attached to `academic-writing`, `project-scaffolding` and `software-testing`; a PDF is a release artifact that needs verification.

- Keep editable semantic source as the source of truth. Rebuild from pinned inputs where practical; record generator/library version, fonts and assets. Avoid editing only the exported PDF when the source is available.
- Check page size, margins, orientation, page breaks, headings, lists, tables, footnotes, references, hyperlinks, metadata and embedded fonts at normal and enlarged text. Prevent clipped content, orphaned headings and rasterized text unless an image is intentional.
- For accessibility, inspect tags, reading order, document language, table headers, link names and text alternatives; verify with both a checker and a manual read-through. State the applicable PDF/UA or WCAG target and the limits of the chosen checker.
- Reopen the final exported file, extract text to detect missing/reordered content, check links and page count, and render every page or a justified sample for visual defects. Compare against the source after the final edit; report the artifact path and unchecked properties.
