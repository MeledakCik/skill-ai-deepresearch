# AGENTS.md

This project ships focused skills. Load only the one that matches the task, and inside it open only the reference file you need:

- `skills/deep-research-council/SKILL.md`: Runs a rigorous, budget-aware research process and writes cited, calibrated reports.
- `skills/platform-migration/SKILL.md`: Researches and plans migrations of existing products between web, Android, iOS, desktop and macOS.
- `skills/research-data-analysis/SKILL.md`: Analyzes datasets and quantitative evidence reproducibly, including data quality, uncertainty, study design and sensitivity checks.
- `skills/web-ui-design/SKILL.md`: Designs product UIs and adapts supplied screenshots across mobile and desktop.
- `skills/ui-component-motion/SKILL.md`: Builds custom interactive web components and purposeful UI animations around a product workflow.
- `skills/natural-writing/SKILL.md`: Drafts or rewrites prose so it reads like a skilled human instead of an AI.
- `skills/academic-writing/SKILL.md`: Guides academic writing for skripsi, tesis and disertasi (S1-S3, Bab I-V), journal papers, research proposals and lab reports, with claim-evidence mapping and verified citations.
- `skills/project-scaffolding/SKILL.md`: Sets up new software projects: stack research with versions verified from official registries, architecture decision records, repo structure, quality rails and one working vertical slice, plus short product specs.
- `skills/infrastructure-iac/SKILL.md`: Plans, writes and reviews cloud infrastructure and delivery pipelines (Terraform or OpenTofu, Kubernetes, CI/CD, DNS, CDN, TLS, observability, backups and DR) using an author/reviewer workflow with human approval before any production change.
- `skills/android-compose/SKILL.md`: Builds and reviews Android apps with Kotlin and Jetpack Compose: modularization, MVI, Navigation 3, coroutines, Koin, Gradle convention plugins, tests and OWASP MASVS security.
- `skills/skill-security-audit/SKILL.md`: Audits AI agent skills, plugins and scripts for security risks (remote code execution, reading secrets, unsafe shell, path traversal, unverified downloads) and gives a scored report, plus safe secret-handling patterns.
- `skills/application-security/SKILL.md`: Threat-models and reviews security in user-owned web applications and APIs.
- `skills/database-and-storage/SKILL.md`: Designs and fixes the data layer of an application: schema and normalization, indexes and query plans, N+1 queries, zero-downtime migrations, transactions, Redis or Upstash caching and TTLs, and verified backup and restore.
- `skills/api-backend-architecture/SKILL.md`: Designs and reviews application APIs and backend services: REST, OpenAPI, GraphQL and gRPC contracts, cursor pagination, idempotency keys, rate limits, timeouts, retries, circuit breakers, versioning, webhooks, queues and provider fallback, plus deterministic PDF, Word and LaTeX generation.
- `skills/debugging-and-observability/SKILL.md`: Finds the root cause of runtime errors, crashes, slowness, memory leaks and race conditions with hypothesis-driven debugging, profiling, structured logs, metrics and OpenTelemetry traces, and writes blameless postmortems.
- `skills/ai-llm-engineering/SKILL.md`: Builds and evaluates product features that use language models: evaluation sets and regression checks for prompts, RAG chunking and hybrid search, structured output validation, model routing by cost and latency, tool design and prompt-injection defense in application code.
- `skills/release-engineering/SKILL.md`: Prepares and checks software releases: Git hygiene, change review checklist, semantic versioning, changelog from commits, rollback plan and verification of the built bundle across several targets.
- `skills/code-refactoring-and-legacy/SKILL.md`: Restructures existing code without changing behavior: characterization tests, strangler fig replacement, splitting god modules, breaking circular dependencies, removing dead code and running codemods or AST transforms.
- `skills/performance-and-cost-engineering/SKILL.md`: Measures and improves runtime speed and running cost of software: bundle size, cold starts, layered client, CDN and edge caching, memory use, cloud and egress estimates and API cost per 1,000 requests.
- `skills/incident-response-and-forensics/SKILL.md`: Handles a suspected or confirmed security incident on systems the user owns: log triage, indicators of compromise, containment, evidence preservation, safe static inspection of a suspicious file, APK or binary, eradication and recovery.
- `skills/technical-docs-and-adr/SKILL.md`: Writes and maintains technical project documents: architecture decision records, RFCs, C4 or Mermaid architecture diagrams, operational runbooks, onboarding guides and READMEs that stay in step with the code.
- `skills/software-testing/SKILL.md`: Plans, writes, reviews and debugs tests for existing software across unit, integration, API and browser layers.
- `skills/ai-video-production/SKILL.md`: Plans AI-generated videos for tools such as Dreamina/Seedance, Veo, Sora, Kling and Runway: brief, reference board, shot list, prompt anatomy, iteration budget, editing plan and rights checks.
- `skills/token-efficiency/SKILL.md`: Reduces token use in agent, chat and research workflows while retaining evidence and checks.
- `skills/mcp-workspace/SKILL.md`: Operates available MCP, CLI, file, browser, computer use and phone use tools for authorized tasks.
- `skills/codebase-memory/SKILL.md`: Saves and recalls concise, verifiable project knowledge across sessions in a Git worktree.
- `skills/hermes-agent/SKILL.md`: Configures and troubleshoots Nous Research Hermes Agent skills, profiles, memory, toolsets and MCP connections.
- `skills/usage-limit-recovery/SKILL.md`: Preserves verified partial work and resumes interrupted tasks when session, weekly or free-tier usage limits approach or a host reports quota exhaustion.

## Skill growth policy

- Keep at most 28 skills. `evals/test_skill_catalog.py` enforces the ceiling and the description limits.
- Default to a reference file under an existing skill. Create a skill only when its request, workflow and output differ from every existing one, and at least five realistic prompts would select it.
- Framework, language and vendor detail always goes into `references/`.
- When two skills would answer more than about 40% of each other's trigger prompts, merge them or move one into the other's references.
- A new skill needs a "Not for" limit naming its neighbors, three positive prompts and one near-miss prompt per neighbor in `evals/trigger-tests.md`.
- Put `last_verified: YYYY-MM-DD` under the heading of a section with versions, limits, laws or tool behavior that can change. Change the date only after opening the source.
- Edit `deep-research-domain-council/SKILL.md` and `scripts/sync.py`, then run the sync. Never edit generated copies.

## Git publishing preference

The user has authorized direct commits and pushes to `origin/main` for completed updates in this repository. After completing a requested change, commit only the files related to that change and push to `main` without creating a pull request. Fetch and inspect the remote first; never force-push. If `main` has diverged, conflicts appear, or the remote rejects the push, stop and report the blocker instead of overwriting history.
