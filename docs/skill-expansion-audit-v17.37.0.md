# Skill expansion audit — v17.37.0

**Reviewed:** 25 December 2026 (UTC)
**Repositories:** skill-ai-deepresearch and depup-studio
**Outcome:** 30 → 31 catalog skills; the new skill covers cross-version evaluation and trace evidence for LLM agents.

## Why one new skill

The recurring job is deciding whether an existing agent configuration changed task outcomes or runtime behavior safely. Its primary artifact is a versioned evaluation plan and trace-based release report. This trigger is distinct from:

- skill-development-and-evaluation, which measures whether a reusable instruction skill triggers and improves its task;
- ai-llm-engineering, which designs and implements an LLM application or agent workflow;
- software-testing, which implements and diagnoses application tests;
- debugging-and-observability, which finds the cause of a specific runtime defect or incident.

The new agent-evaluation-observability skill owns frozen task sets, run manifests, trace contracts, grading, repeated comparisons, safety gates and release evidence. Three new routing cases include the positive trigger plus close matches for application test authoring and incident diagnosis.

## Changes

### New skill and evaluation material

- Added agent-evaluation-observability with C24 guidance for outcome versus action grading, trace provenance, holdouts, repetitions, incomplete evidence, grader calibration, safety gates, latency/cost and protected telemetry.
- Added a focused [agent evaluation and observability lab](../training/agent-capabilities/agent-evaluation-observability-lab.md), linked existing evaluation-science and live-harness labs, and added a fifth paired routing scenario.
- Updated the curriculum to version 2.2 with an agent evaluation module. The synthetic agent capability pack remains at 48 cases; it is not a live-model score.

### Existing guidance deepened

- C10 now requires scoped, versioned, expiring checkpoints for long workflows; resume revalidates access and reconciles uncertain side effects.
- Application security now includes agent/tool/memory/identity boundaries and OWASP agentic threat prompts. The threat map and red-team labs remain the detailed exercise references.
- C23 and the MCP migration lab cover resource/audience-bound authorization, no token passthrough, step-up scope handling and bounded retry tests.
- Z4 and the live evaluation harness add event-aware browser evidence with a note that WebDriver BiDi remains a Working Draft and support must be verified per browser/driver. Phone resume requires fresh state and approval checks.
- Updated Claude, Codex, Gemini, GitHub and OpenCode skill distributions through the central generator.
- Added the 31st skill, its lab and updated training links to the bilingual Depup Studio catalog.

## Source review

| Source | Application |
|---|---|
| [OpenAI — Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals) | Trace model/tool/guardrail/handoff behavior; compare the same records before/after changes; test final responses and important intermediate actions. |
| [OpenAI — Testing agent skills systematically with evals](https://developers.openai.com/blog/eval-skills) | Keep skill-document quality evaluation separate from runtime agent evaluation; grade captured traces and artifacts against explicit checks. |
| [OWASP — Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/) | Threat prompts for goal hijack, tool misuse, identity/privilege, supply chain, code execution, memory/context, inter-agent communication, cascading failure, human trust and rogue agents. |
| [MCP — Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) and [security considerations](https://modelcontextprotocol.org/specification/2026-07-28/basic/authorization/security-considerations) | Resource/audience token validation, token isolation, protected storage, PKCE, bounded step-up and rejection of token passthrough. |
| [W3C — WebDriver BiDi](https://www.w3.org/TR/webdriver-bidi/all/) | Browser event observation is described as a Working Draft; the material requires capability checks and treats event support as browser/driver specific. |

## Verification

- Generator: python scripts/sync.py completed at version 17.37.0 and generated 31 skills.
- Distribution checks: 3 tests passed.
- Skill routing and other evals tests: 23 passed; the development routing corpus validates 36 cases and five paired scenarios.
- Agent capability tests: 27 passed; the synthetic case pack validates 48 cases across 17 suites.
- Live routing smoke: Codex CLI 0.179.0 using its configured `gpt-6-luna` model classified all 36 synthetic routing prompts in one read-only batch; 36/36 matched the expected skill after a boundary clarification. The preceding batch was 35/36: `AGENT-TEST-01` was routed to the new evaluation skill. We clarified that the new skill owns cross-version/repeated agent benchmarks, while a one-application test matrix belongs to software-testing, and made that case explicit before rerunning the same 36 cases. A separate three-case smoke repeated three times matched 9/9 before this refinement.
- Separate live holdout: 31 new synthetic prompts, one for each catalog skill, were stored apart from their labels. Codex CLI 0.179.0 with `gpt-6-luna` received prompts and skill names only. Across three same-order batch repetitions, it matched 93/93 routes; all 31 cases were unanimous across repetitions, with no incomplete runs. Usage was 42,437 input and 2,043 output tokens; cost was unavailable. The open holdout is now consumed for future independent-claim purposes; the same corpus should not be used to tune instructions and then presented as unseen validation.
- The router received only case IDs and task prompts, not expected labels; the local scorer compared its JSON output with the labels afterward. No task prompt was executed and no tool call was part of the routing task. This is a small, same-corpus smoke check after an instruction change, not an unbiased estimate of routing quality; an independently authored holdout set is still needed.
- The final 36-case call reported 16,494 input tokens and 1,027 output tokens; usage cost was not available.
- Playwright fixture: the positive browser adapter run passed for `CU-01`, and three Node tests passed across safe fill, prohibited submit, and incomplete trace behavior. The saved run is `evals/agent-capabilities/runs/browser-fixture-cU01-20261225`. It used a deterministic driver and mock form, not a model-controlled browser session.
- Site: npm.cmd run typecheck passed; npm.cmd run build passed and generated 22/22 pages.
- Diff whitespace check passed.

## Limits

The CLI smoke check exercises live model skill selection against synthetic prompts. The Playwright result uses a deterministic driver. Neither establishes live agent tool behavior, production reliability, or security certification. No model-controlled browser/phone runtime, production service, or production MCP server was tested. The standard provider API key variables, configured browser/Android evaluation drivers and ADB were unavailable; the depup MCP connection also reported expired authentication and was not used. WebDriver BiDi support must be confirmed for the actual browser and driver; the W3C document is a Working Draft.
