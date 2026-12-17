# AGENTS.md

This project ships focused skills. Load only the one that matches the task, and inside it open only the reference file you need:

- `skills/deep-research-council/SKILL.md`: Runs a rigorous, budget-aware research process and writes cited, calibrated reports.
- `skills/platform-migration/SKILL.md`: Researches and plans migrations of existing products between web, Android, iOS, desktop and macOS.
- `skills/research-data-analysis/SKILL.md`: Analyzes datasets and quantitative evidence reproducibly, including data quality, uncertainty, study design and sensitivity checks.
- `skills/web-ui-design/SKILL.md`: Designs product UIs and adapts supplied screenshots across mobile and desktop.
- `skills/ui-component-motion/SKILL.md`: Builds custom interactive web components and purposeful UI animations around a product workflow.
- `skills/natural-writing/SKILL.md`: Drafts or rewrites prose so it reads like a skilled human instead of an AI.
- `skills/academic-writing/SKILL.md`: Guides academic writing for skripsi, tesis and disertasi (S1-S3, Bab I-V), journal papers, research proposals and lab reports, with claim-evidence mapping and verified citations.
- `skills/project-scaffolding/SKILL.md`: Sets up new software projects: stack research with versions verified from official registries, architecture decision records, repo structure, quality rails and one working vertical slice.
- `skills/infrastructure-iac/SKILL.md`: Plans, writes and reviews cloud infrastructure and delivery pipelines (Terraform or OpenTofu, Kubernetes, CI/CD, observability, backups and DR) using an author/reviewer workflow with human approval before any production change.
- `skills/android-compose/SKILL.md`: Builds and reviews Android apps with Kotlin and Jetpack Compose: modularization, MVI, Navigation 3, coroutines, Koin, Gradle convention plugins, tests and OWASP MASVS security.
- `skills/skill-security-audit/SKILL.md`: Audits AI agent skills, plugins and scripts for security risks (remote code execution, reading secrets, unsafe shell, path traversal, unverified downloads) and gives a scored report, plus safe secret-handling patterns.
- `skills/application-security/SKILL.md`: Threat-models and reviews security in user-owned web applications and APIs.
- `skills/software-testing/SKILL.md`: Plans, writes, reviews and debugs tests for existing software across unit, integration, API and browser layers.
- `skills/ai-video-production/SKILL.md`: Plans AI-generated videos for tools such as Dreamina/Seedance, Veo, Sora, Kling and Runway: brief, reference board, shot list, prompt anatomy, iteration budget, editing plan and rights checks.
- `skills/token-efficiency/SKILL.md`: Reduces token use in agent, chat and research workflows while retaining evidence and checks.
- `skills/mcp-workspace/SKILL.md`: Operates available MCP, terminal/CLI, desktop, browser and file tools for authorized workspace tasks.
- `skills/codebase-memory/SKILL.md`: Saves and recalls concise, verifiable project knowledge across sessions in a Git worktree.
- `skills/hermes-agent/SKILL.md`: Configures and troubleshoots Nous Research Hermes Agent skills, profiles, memory, toolsets and MCP connections.
- `skills/usage-limit-recovery/SKILL.md`: Preserves verified partial work and resumes interrupted tasks when session, weekly or free-tier usage limits approach or a host reports quota exhaustion.

## Git publishing preference

The user has authorized direct commits and pushes to `origin/main` for completed updates in this repository. After completing a requested change, commit only the files related to that change and push to `main` without creating a pull request. Fetch and inspect the remote first; never force-push. If `main` has diverged, conflicts appear, or the remote rejects the push, stop and report the blocker instead of overwriting history.
