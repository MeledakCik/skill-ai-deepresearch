# Skill expansion audit — v17.36.0

**Reviewed:** 24 December 2026 (UTC)
**Repositories:** `skill-ai-deepresearch` and `depup-studio`
**Outcome:** 28 → 30 catalog skills; additional overlapping workflows are on-demand references under existing skills.

## Why this update

The supplied directories and article point to recurring workflow areas around skill authoring/evaluation, browser automation, front-end performance, security, research and external app actions. Their lists are useful for discovery, but listing volume and install rank are not task-quality evidence. The Composio collection separates instructions for how an agent works from MCP access and executable tools, and groups examples across documents, engineering, data, business, communication, media and security. The Agent Skills directory adds search/category discovery. The Medium article reports an author-selected list based partly on installation counts; this audit uses it as an interest signal only, not as an independent quality benchmark. ([Composio collection](https://github.com/ComposioHQ/awesome-claude-skills) · [Agent Skills directory](https://agent-skills.cc/) · [Medium analysis](https://chriskuiper.medium.com/breakdown-i-analyzed-1-000-ai-agent-skills-these-are-my-top-10-c3c966a506c4))

The supplied `1000factors.ru/en/skills/` page could not be opened by the research browser. No claim from that page is used here.

## Added skills

1. **`skill-development-and-evaluation`** — specifies positive and negative triggers, overlap checks, development/holdout separation, matched base-vs-skill comparisons, reviewer calibration, safety gates and honest reporting of denominators and limits.
2. **`mcp-server-development`** — covers server-side MCP design and implementation: capability/tool schemas, transport and authorization boundaries, server-enforced resource ownership, bounded outputs, cancellation, safe logging, security tests and client interoperability.

## Deepened as references

The project rules reject a new skill when its trigger/workflow overlaps an existing skill by more than 40%. Accordingly:

- `mcp-workspace` keeps live browser/computer/phone operations under Z4 and now distinguishes observation from writes, state changes from stale coordinates, permissions, approval scope, and result verification. The new server-development skill owns code that implements an MCP server.
- `ai-llm-engineering` expands C10 with bounded agent loops, memory provenance/expiry, tool permissions, idempotent retries, cancellation and evaluation of tool traces plus final application state. This keeps general agent architecture close to existing LLM product engineering.
- `performance-and-cost-engineering` deepens C12 for React/Next.js: installed-version checks, server/client boundaries, request waterfalls, bundle import chains, cache invalidation and route-level measurement. The official Next.js guidance covers its automatic optimizations and bundle-analysis workflow; version-specific APIs still need a local check. ([production checklist](https://nextjs.org/docs/app/guides/production-checklist) · [package bundling](https://nextjs.org/docs/app/guides/package-bundling))
- `software-testing` adds X7 for agent/browser/mobile behavior, where final application state and intermediate actions are checked separately. Fixture-only tests are not described as live model evaluation.

MCP server guidance follows the official separation of host, client, server, protocol primitives and transport; HTTP authorization guidance requires checking the current normative specification instead of reusing stale OAuth examples. ([MCP architecture](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture) · [MCP authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization))

## Training, routing and website

- Added two training labs: skill development/evaluation and MCP server development.
- Extended the curriculum with modules 9 and 10.
- Added nine routing cases (24 → 33) covering positive and near-miss routes for skill evaluation, MCP server vs client operation, agent architecture, Next.js performance, computer/phone operation, and agent testing. Cases and CI validation establish dataset/schema integrity only; model behavior still requires matched live runs.
- Updated the Depup Studio skill catalog to 30 entries and added localized search and category filtering. The two new skills link to their repository folders; training links point to the labs and this audit.

## Verification record

The routing corpus is a structural contract; it is not a claim of live model quality.

- `python scripts/sync.py` — passed; generated 30 skills at 17.36.0 and refreshed native host/adapters.
- `python scripts/test_distribution.py` — 3 tests passed, including bundle integrity and verified-reference metadata.
- `python -m unittest discover -s evals -p "test_*.py" -v` — 19 tests passed, including the 33-case skill-routing corpus and overlap checks.
- `python -m unittest discover -s evals/agent-capabilities -p "test_*.py" -v` — 27 tests passed.
- `python -m unittest discover -s evals/deep-research/scripts -p "test_*.py" -v` — 9 tests passed.
- `python evals/agent-capabilities/score_results.py --validate-cases` — valid, 48 synthetic cases.
- `git diff --check` — passed in both repositories.
- Depup Studio `npm.cmd run typecheck` — passed.
- Depup Studio `npm.cmd run build` — passed; Next.js generated 22/22 static pages.
- Live model scoring and physical-device/browser interaction were not run; fixture/schema checks do not establish them.

## Sources and limits

The two marketplace sources and the Medium article inform topic selection and discovery patterns. MCP and Next.js claims above rely on official docs. Protocol and framework details change, so the skill directs agents to inspect the installed versions and current official docs at task time. This update does not claim a universal skill-quality score or a live benchmark result.
