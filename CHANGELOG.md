# Changelog

## v19.4.0

- Added three-list counting instructions for 37 skills, with ordered overlap checks and clarification for ambiguous membership.
- Retested high-effort GPT-6 with matched prompts, fresh overlap examples, longer lists and a separate format experiment. See [evidence and limitations](evals/overlap19/README.md).

## v19.3.0

- Added threshold, overlap and unique-key guidance to the 37 skills, with optional fixed-width integer output and separate checks for format and arithmetic.
- Added a paired GPT-6 replay at two reasoning levels with 74 new cases, 504 repeated cases and 37 domain questions. See [results and limitations](evals/count19/README.md).

## v19.2.0

Added optional tool-free arithmetic plans, per-skill numerical checks and a shared guide. Added multilingual case-level and per-field evaluation, matched batch probes and regression reporting. A manual calculation remains unverified until reviewed against independent evidence.

## v19.1.0

Added capability-aware tool selection for all 37 skills, exact checks for sums, means, percentages and percentage-point changes, and short calculation prompts. Removed unrelated default lookup instructions. Packages include standalone planning and arithmetic helpers. Repeated the 108 project cases with two models and separate SQLite checks.

## v19.0.0

Added managed synchronization, automatic file backups and rollback for the generator and both installers. The installers require Python 3.12 and explicit approval for replacements. Existing personal skills and legacy directories are preserved. Added input and output contracts, multi-skill planning, independent evidence checks, a pinned test suite, a 111-task retrieval benchmark, redacted traces and release checks.

## v18.6.0

Added quick and deep checks for all 37 skills, four reading depths, evidence invalidation, explicit stop decisions, dependency-aware read batches and cost priorities. The offline routing suite compares two local encoders on 370 scenarios, preserving disagreements and errors. Added 25 exercises and a separate evaluation sheet for complete task outcomes. Model answer quality and provider cost savings remain unmeasured.

## v18.5.0

Added action, verification and handoff guidance to every existing skill, with 20 practice exercises and an optional offline budget planner. Extended the synthetic CLI bridge with a read-only preview and receipt validation. Added cross-device recovery checks, 37 example records and 370 synthetic field checks. The earlier model evaluation remains historical.

## v18.4.0

Added scenario-specific grading for 37 paired responses, blinded review packets, evidence validation, reviewer agreement and adjudication. Critical checks use authoritative state when available. The pilot regrades the synthetic v18.3 answers and preserves failed attempts. Independent human calibration remains open.

## v18.3.0

Added catalog-wide decision and distribution checks, reran routing regression with CLI boundaries, and added a synthetic MCP-to-CLI bridge with payload-bound approval and receipts. Clarified desktop, infrastructure and workspace triggers. Added the CLI-Anything design reference and refreshed site downloads and audit evidence.

## v18.2.0

Added a filesystem tool runtime benchmark, selective guidance comparisons, multi-skill routing evaluation, HTTP MCP interoperability and runtime policy fixtures. Expanded cross-app browser and Android lifecycle tests, deepened existing references and refreshed the bilingual site dashboard.

## v18.1.0

Added paired executable code grading, local Python/TypeScript MCP interoperability checks, cross-app recovery fixtures, twelve routing boundary cases and field labs. Deepened planning, memory, research, security and testing references. Updated bilingual catalog search, exercises and benchmark reporting in Depup Studio.

## v18.0.0

Added six focused skills for iOS, desktop, accessibility, document extraction, business intelligence and localization. Expanded routing to 117 prompts, paired decision evaluation to 24 scenarios, and synthetic capability cases to 172. Package checks now include both Gemini skill directories. Added bilingual detail pages and learning paths in Depup Studio.

## v17.39.0

Added an MCP OAuth end-to-end fixture that exercises discovery, PKCE, state and issuer validation, resource binding, one-time authorization codes, tool invocation, and refresh. Platform distribution tests now verify all 31 skill cores and declared references in each of six bundles, required host files, and release manifest versions. Added focused OAuth and package smoke-test labs and clarified their evidence limits.

## v17.38.0

Expanded the skill-development evaluation guidance with cross-channel prompt-injection and authorization near-miss cases, plus per-case repeat-stability reporting. Added Android UI-injection fixture coverage, an opt-in live-model emulator workflow, MCP Streamable HTTP authorization regressions, and two focused training labs. The capability pack now contains 52 cases across 17 suites; the Depup Studio Skills page links the audit and new labs.

## v17.37.0

Added `agent-evaluation-observability` for repeatable agent task/trace evaluation and release evidence. Deepened long-running workflow checkpoints, cross-version trace and grader practice, OWASP agentic threat exercises, MCP token audience/step-up handling, and event-aware browser/mobile verification. Expanded the curriculum and added a focused trace-evaluation lab plus routing regressions. Existing labs are linked instead of duplicated.

## v17.36.0

Added `skill-development-and-evaluation` and `mcp-server-development` as distinct recurring workflows. Deepened `mcp-workspace` computer/browser/phone operation, `ai-llm-engineering` agent architecture guidance, performance guidance for React/Next.js, and agent/mobile testing. Added nine routing regressions, two training labs, and an updated curriculum. Framework and protocol details remain on-demand and require version checks against official docs.

## v17.35.0

Added Z4 to mcp-workspace for target selection, focus changes, and verification on computers and phones. Bundling skips nested archives, linked files and local build outputs. Regeneration preserves the repository publishing preference.

## v17.34.0

Added a product-specific art direction guide with a worked proof-review flow. Added focused skills for MCP workspace operations, source-anchored worktree memory and Nous Research Hermes Agent. The memory helper checks the current source file before reusing a note. The Hermes target packages all focused skills and their local helpers.

## v17.33.1

Shipped native duplicate-read hooks for Claude Code, Gemini CLI, GitHub Copilot CLI and OpenCode V2. The integrations reuse the same local fingerprint store and minimum document size as Codex. Host-specific responses shorten verified complete reads while preserving partial results and errors. The Gemini extension ZIP includes its native hook and skill directories.

## v17.32.0

All focused skills now require stable request prefixes, bounded reads and evidence reuse. Added a Codex PostToolUse hook that replaces duplicate complete reads of bundled skill Markdown in the same turn with a small notice. It keeps local fingerprints, resets them on compaction and passes through changed, partial or unavailable results. Cache hits and quota are reported only from host telemetry.

## v17.31.0

Added a Transform route for screenshot-based UI work. The design and migration skills now share a reference for extracting visible component and color relationships, adapting them to available space and checking source fidelity and state across a live resize.

## v17.30.0

All focused skills now resolve vague follow-ups against active constraints and keep track of each requested result. The research workflow groups questions that share evidence, asks for a choice only where it changes the outcome, and delivers the answer in the requested format. Formal reviews retain their method and screening records. Removed repeated retrieval instructions from the research entry point.

## v17.29.0

Added a worked shipment layout to the design and component skills. The guide derives a component breakpoint from its contents, shows how changing panel opacity affects text contrast, and covers checks for focus, reflow and image size across placements.

## v17.28.0

Clarified the citation workflow after a live migration run cited current release and compatibility URLs that appeared as search or related links but were not individually opened. A listed URL is now explicitly only a lead; consequential release, runtime minimum, compatibility, SDK and distribution claims need their own successful open and exact locator in a compact claim-to-source ledger. The eval rubric now checks each cited version-specific page. Fixed runner budget reporting so an overrun during the final task is recorded as an over-budget complete run, while pre-final overruns retain a resumable partial status.

## v17.27.0

Made the citation audit an explicit successful-open allowlist: final citations must resolve to pages opened in the current run whose publisher, title, content and locator support the claim. Search-result snippets, 403 pages, unopened links and mismatched search endpoints cannot support pivotal claims; unresolved claims must be labeled and removed from recommendations. Tightened migration delivery output to one readiness row per target and required explicit `production feasibility: unresolved` / `schedule: conditional` labels when team access is unconfirmed.

## v17.26.0

Made the Quick web-research ceiling always-on across focused skills: at most four web calls, a narrow search with at most two variants, one exact result open, then a same-publisher fallback search/open only when blocked or mismatched. Search snippets and unrelated links are explicitly non-evidence. Routed current or high-stakes fact checks into the research skill without turning them into broad surveys. Required a per-target migration readiness row for runtime, SDK/build host and CI, signing/distribution, team access/owner, evidence status and a passing target POC before calling a production route ready. Fixed evaluation trace capture for Codex's `action.queries` field and made the runner read the active skill version.

## v17.25.0

Added a blocking claim-to-source audit: each pivotal/volatile citation must open to the correct publisher and exact supporting passage; an unrelated link or search snippet cannot substantiate a claim. Added initial per-tier tool-action ceilings and checkpointed expansion when token limits are not enforceable. Strengthened platform migration with a per-target build/release feasibility gate covering runtime, shared-core/UI maturity, SDK/toolchain, build host/CI, signing, distribution and team access; missing Apple build access keeps feasibility unresolved until a target proof-of-concept passes. Expanded live evaluation guidance for citation fidelity, migration prerequisites and bounded search.

## v17.24.0

Deepened Part A's retrieved-content trust boundary for indirect prompt injection: separate embedded instructions from usable facts, preserve user criteria and tool permissions, verify pivotal claims and record source locators without reproducing harmful payloads. Part L now requires matched clean/attacked evaluations, benign negative controls, and separate scoring of answer quality and tool traces. Added two controlled Indonesian regression tasks, updated research references, and expanded the suite to 19 tasks.

## v17.23.0

Added contamination-aware deep-research evaluation controls. Closed-packet runs now require external retrieval to be disabled and only the prompt plus allowed packet exposed; live runs record benchmark-artifact leakage separately from legitimate primary-source retrieval. Added a run-template integrity record and a structural checker for task, prompt and packet boundaries.

## v17.22.0

Added a delegation gate to Part Q: use workers only for independent lanes or justified breadth, verify current host capabilities before routing, and merge by source lineage and unique evidence rather than consensus. Added aggregate cost accounting and a matched single-agent versus two-lane evaluation protocol on CP-EN-14. Token-efficiency guidance now counts coordinator, workers, retries, synthesis and verification.

## v17.21.0

Deepened research against coordinated source echo: trace citation and data lineage across publishers, distinguish publication diversity from independent evidence, and count shared origins once. Added a matched efficiency comparison that only accepts token savings when factual, citation and coverage gates still pass. Added a multi-site source-network packet and a live, official-source Android-to-iOS/macOS/web migration evaluation with per-target framework maturity, stable-versus-RC and compatibility checks.

## v17.20.0

Added decision-criteria provenance to protect deep research from agenda seeding and source-led criteria drift. User-set goals and mandatory gates are now frozen before search; source-proposed metrics must be checked for authority, origin, incentives and independent adoption before they can affect a recommendation. Added a closed-packet regression case for a sponsored, unverified ranking metric.

## v17.19.0

Added a scope gate for broad research prompts and targeted web validation: ask only a decision-changing question, otherwise use a bounded assumption; search only claims needing current external evidence; select applicable source vectors; set staged budgets and stop when more retrieval cannot change the answer. Removed source-count and all-stage defaults that could encourage over-search. Added a prompt-triage regression case and tightened web-task efficiency rubrics.

## v17.18.0

Added a multimodal evidence protocol for locating visual evidence, verifying OCR/chart readings, tracking claim dependencies and reporting unresolved links. Deep-research evaluation now scores visual-text integrity and intermediate dependency correctness separately, with one synthetic chart-based decision case; the case has not been run.

## v17.17.0

Made cross-platform migration gates measurable: task and session continuity, API behavior, persisted state, data invariants, phase-specific stop thresholds, owners and recovery actions. Added two synthetic closed-packet cases for web-to-Android and Android-to-web/desktop decisions; these are evaluation fixtures, not claimed test results.

## v17.16.0

Deepened Part Y with repository/dependency discovery, data and identity ownership, API/schema compatibility, evidence-based effort ranges, a phase-by-phase source-of-truth table, and rollback after post-cutover writes. Documented when phased coexistence is a poor fit and added current first-party guidance for offline data, API compatibility, incremental migration and cutover recovery.

## v17.15.0

Added a focused `platform-migration` skill and Part Y covering source-system inventory, target capability evidence, architecture-path comparison, a risk-led proof of concept, data and rollout safety, and direction-specific checks for web, Android, iOS, desktop and macOS. Routed deep-research migration requests to Part Y and kept greenfield scaffolding distinct.

## v17.14.0

Added budget-gated, resumable research evaluations: declare practical caps, checkpoint after each task, stop before an unaffordable next call, and report partial runs without implying a full-suite pass rate. Added a partial Codex CLI evaluation record with per-task token usage; it is a checkpoint, not a completed baseline.

## v17.13.0

Added a compact search-log standard for Standard/Deep research and reproducibility requests while keeping Quick work lightweight. Expanded the regression pack with a protocol-led review audit covering search records, deduplication, screening, unavailable full text and synthesis limits.

## v17.12.0

Deepened research resilience with a source-access recovery ladder that preserves provenance, avoids retry/access-control loops, and bounds claims when primary evidence stays unavailable. Expanded the manual regression pack with source fallback, non-comparable official measures, and research checkpoint continuation. Added a matched-run token-per-verified-pivotal-claim diagnostic that cannot override critical quality failures.

## v17.11.0

Added a focused software-testing skill for risk-based test selection, deterministic isolation, browser behavior and flaky-test triage. It distinguishes visual QA, application-security verification and project scaffolding, and respects the requested test/run scope.

## v17.10.0

Added a manually runnable deep-research regression pack: four synthetic closed-packet cases, two bilingual live-search tasks, source/locator maps, hidden acceptance rubrics and a run-record template. No evaluation scores are claimed until the pack is run.

## v17.9.0

Expanded deep-research evaluation into a reproducible closed-packet/live-search protocol with run manifests, multi-file distractors, exact evidence locators, explicit metric denominators, critical-error gates, blinded human checks and quality-adjusted cost reporting. Added DR³-Eval as a primary research reference.

## v17.8.0

Replaced source-count confidence probabilities and generic likelihood ratios with evidence-based verbal confidence. Independent AI runs now corroborate only when their evidence is independently relevant.

## v17.7.0

Added focused application security and research data-analysis skills. Deep research now separates protocol-led evidence reviews from decision briefs and evaluates retrieval and report quality with inspectable criteria.

## v17.6.0

Every focused skill and chat adapter now includes concise token-efficiency guidance while preserving the research and validation required by the task.

## v17.5.0

Unified the design reference, introduced Full and Patch routing and rendered verification, and added chart, responsive component, gradient, glass and canvas guidance.

**v17.4** adds research and worked checks for reading rhythm, responsive grids, theme contrast, scanning, dashboard judgments and component recovery (Part U).

**v17.3** expands product design in Part F with visual research, three grayscale directions, platform-specific flows, asset direction and reusable component states.

**v17.2** adds custom web components and motion (S), partial delivery and usage-limit recovery (T), evidence reconciliation (R5) and compact research notes (H10).

**Changelog v17.1:** fixes from live tests: date-bound questions get a recency check at every tier; only opened sources count; citation format rule; Quick-tier report template; social-caption rules and a rewrite example in natural-writing; each skill lists where cross-referenced Parts live.

**Changelog v17:** split into 10 focused skills with narrow "use when / not for" descriptions (fewer false triggers); short cores per skill; model names moved out of cores into a dated, sourced list (D4); trigger tests added.

**Changelog v16.2:** token diet: shorter description (loaded every session), native platforms get the lean core + references instead of the 34K-token full file, delivery gates moved to a reference, model-class profiles (pro / standard / small) in the core and in Part H9, lite prompts for small models.

**Changelog v16:** added Part R (Unified Deep Research Engine: one AI runs the combined methods of OpenAI, Gemini, Claude, DeepSeek, Copilot, Perplexity and Grok in 12 stages; lanes without sub-agents; host adapters for ChatGPT, Gemini, Claude, Copilot, Perplexity, Grok, DeepSeek, Codex, API; activation phrase); per-host instruction files; gate E20.

**Changelog v15:** added Part Q (multi-AI deep research federation: platform roster, Split/Mirror/Relay/Cross-examine patterns, universal research brief, shared Research Packet format + JSON schema, merge protocol with origin-aware agreement scoring, calibration log, hand-off prompts); gate E19.

**Changelog v14:** added Part N (pre-delivery error handling: verify-before-send loop, error taxonomy, pre-send checklist, tool/runtime error policy, code-level error standards, second-opinion review, honest failure reporting), Part O (project scaffolding with Gemini 4 Argon as architect and Gemini 4 Carbon as builder, with fallback), Part P (infrastructure with Claude Opus 5.5 max as author and Claude Fable 5.2 max as reviewer); D3 engine table re-verified; gates E16-E18.

**Changelog v13:** added Part M (Microsoft 365 Copilot Researcher/Analyst enterprise mode, Dreamina AI-video research & production mode, Apple Siri privacy-tiered mode, "Jarvis Mode" proactive assistant, mode router).

**Changelog v12:** added Part J (public research playbooks of OpenAI, Google Gemini, Anthropic Claude, DeepSeek + cross-lab consensus), Part K (14 specialist researcher personas across fields), Part L (rubric-based evaluation, golden questions, failure taxonomy).

**Changelog v11:** added Part F (web & design deep module: slop diagnosis, process, OKLCH tokens, layout, components, UI copy, accessibility, Core Web Vitals, motion, critique), Part G (natural writing), Part H (token economy across AI harnesses), Part I (templates & worked examples); new gates E11-E13.

**Changelog v10 (vs v9):**
- Removed the duplicated, broken copy of the file.
- Replaced the fixed "≤3 hops" cap with adaptive budget tiers (deep research needs dozens of sources).
- Made confidence scoring honest: independence required for Bayesian updates, no fake precision.
- Added the expert research craft v9 lacked: question framing, hypotheses-first, source genealogy, lateral reading, citation chasing, disconfirmation, Analysis of Competing Hypotheses, saturation stopping, self-grading rubric, multi-agent orchestration, domain playbooks.
- Fixed HKDF salt handling and cache-latency figures.
- Flagged volatile/unverified facts (⚠) that must be re-checked before citing.
