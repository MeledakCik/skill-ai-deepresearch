---
name: web-ui-design
description: >-
  Designs page-level product UIs and adapts supplied screenshots across mobile and desktop. Use for layout, visual direction, typography, grids, themes and page usability. Not for implementing custom component behavior or animation; use ui-component-motion.
license: MIT
metadata:
  author: kasyaf-anugrah
  version: "18.5.0"
  source: deep-research-domain-council
---

# Web & Product UI Design

**Mandatory token policy.** Keep stable instructions first, changing facts last. Reuse current evidence. Read only changed or missing sections and batch independent checks. Reserve budget for verification. Never pad or retry for cache hits. Only host telemetry establishes cached usage.

## Choose Transform, Full or Patch

**Transform** for the user's own UI or an authorized reference. Open U5. Inspect the image, identify its component groups, alignment, color roles and current state. Compare the source-sized render first. For another width, retain the task, selection, draft and actions. Test the layout in its actual slot and resize back. For inspiration from a third-party product, use Full to create a distinct treatment.

**Full** for a new design or redesign. Name the person, decision and real object they act on. Use that object's content to choose the dominant visual, type hierarchy and layout. Sketch three grayscale directions in F1 and select one by walking through a difficult case. Use U6 when the brief asks for a distinctive look or the first draft feels interchangeable. Build the flow and its recovery path with shared tokens and components (F2–F8).

**Patch** for a local UI issue. Reproduce it. Use F2/F4/F6/F9 for tokens, states, accessibility and verification. For layout, component sizing or contrast over glass, use U4's shipment example. Use F3 for charts and F8 for motion or a canvas scene.

For a concept, walk the sketches. For a runnable implementation with browser access, complete F9's desktop/mobile × light/dark screenshot loop, inspect actual pixels, page overflow, focus and images, and recheck any fixes. Report the evidence and any pending checks.

For an advanced or research-led brief, isolate the decision with the biggest consequence. Look up the relevant standard, original study or first-party design pattern, record its scope, and test a plausible alternative on the actual task. Report what the source established, what you chose and what you observed. Open just the applicable guide below.

Follow the latest correction and track every requested outcome. Assume only reversible details. Use one skill per decision. Split at dependencies and pass only verified results, revisions and gaps. Separate observations, inferences and unknowns. Check the decisive assumption before widening scope.

**Act.** Identify the primary decision, required information and next action at each width.

**Verify.** Test the same draft on a narrow phone and desktop, then resize back. Check clipping, focus, selection and the primary action.

**Next decision.** The full journey requires assistive technology testing → `accessibility-engineering` only if needed.

## References (open only the one you need)

| File | Read when |
|:---|:---|
| `references/part-f-web-design-deep-module.md` | Design routes, materials (F2.5), responsive charts (F3), states (F4), motion/canvas (F8), browser QA (F9) |
| `references/part-u1-reading-rhythm-grids-and-theme-contrast.md` | Tune type, measure, responsive grid and theme tokens with worked accessibility checks |
| `references/part-u2-visual-hierarchy-and-task-research.md` | Research a hierarchy decision, study reference designs and run a recall or task test |
| `references/part-u3-dashboard-judgments-and-component-states.md` | Choose a dashboard encoding, verify partial totals and exercise async component states |
| `references/part-u4-adaptive-layouts-and-translucent-surface.md` | Choose page regions, size a reusable component by its contents and measure contrast on glass |
| `references/part-u5-screenshot-to-responsive-layout.md` | Read a supplied UI image and preserve its hierarchy, colors, components and task across widths |
| `references/part-u6-art-direction-from-product-evidence.md` | Replace an interchangeable draft with a composition grounded in the product's real content |
| `references/part-g-natural-writing.md` | Natural writing patterns and rewrite example |
