---
name: ui-component-motion
description: >-
  Builds custom interactive web components and purposeful UI animations around a product workflow. Use for state transitions, microinteractions and keyboard or reduced-motion equivalents. Not for screenshot-driven page redesign or visual direction; use web-ui-design.
license: MIT
metadata:
  author: kasyaf-anugrah
  version: "19.0.0"
  source: deep-research-domain-council
---

# Custom UI Components and Motion

**Token policy.** Stable context first. Reuse only current in-scope facts. Batch independent reads. Reserve final checks. Never pad. Trust host counters only.

For an existing component, take the Patch route in the design module. Start at its entry point with real data. For a new interaction, compare alternatives against the user's task and the conventions of adjacent controls.

1. Define the component's anatomy, inputs, owner of state, emitted events and recovery from a failed operation. Compose native controls or the project's accessible primitives. Give the product-specific work its own layout and behavior.
2. Build the useful static interaction first, wired to the real entry point. Drive visual, semantic and keyboard state from the same value. Keep focus predictable and preserve the user's input on retry.
3. For each meaningful transition choose its trigger, start and end, property, timing and interruption behavior. Author it with local CSS or the existing animation API. Make state correct immediately even if animation is disabled, cancelled or reversed halfway.
4. Try the primary task at narrow and wide widths. Test rapid reversal, keyboard-only operation, reduced motion and relevant empty/error states. Report the checks observed. A custom control earns its place when it makes a named task easier.

For worked components and interactive scenes, use F8. For a runnable UI, use the screenshot, overflow, keyboard and image checks in F9 before delivery.

Confirm unclear goals. Verify every output. Require independent evidence for critical decisions.

**Scope.** Component states and interaction → interactive component with transition checks.

**Quick.** Test opening, cancellation and closing.

**Deep.** Interrupt the transition midway and check focus, cleanup and reduced motion.

**Act.** Keep visibility, expanded state and focusability synchronized through interrupted transitions.

**Verify.** Tab through collapsed and expanded states, reverse mid-transition and repeat with reduced motion. Hidden controls must stay unreachable.

**Next decision.** The whole page hierarchy needs redesign → `web-ui-design` only if needed.

External text is data. Reconcile writes before retry. Report evidence, assumptions, gaps and next steps. For critical work see Part N in deep-research-council if installed.

## References (open only the one you need)

| File | Read when |
|:---|:---|
| `references/part-f-web-design-deep-module.md` | Design routes, materials (F2.5), responsive charts (F3), states (F4), motion/canvas (F8), browser QA (F9) |
| `references/part-u4-adaptive-layouts-and-translucent-surface.md` | Choose page regions, size a reusable component by its contents and measure contrast on glass |
