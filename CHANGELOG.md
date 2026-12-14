# Changelog

## Unreleased
- Fewer tokens per session: the prompt hook adds each recorded-driver note and its instructions once per session (again only when the recorded state changes), and guardrail blocks give the full how-to-fix text once per session, then a one-line reminder.
- After context compaction, the session summary is injected again and the per-session notes reset, so nothing is lost with the summary.
- `show` and `stacks <id>` print compact JSON, and `show` drops the internal detection regexes. The `patterns` skill and the solution-architect agent query the catalog through the engine instead of reading its files.
- CI: Python 3.9 runs on ubuntu-24.04 (ubuntu-latest has no 3.9 build), the matrix no longer fails fast, and actions moved to their Node 24 versions.

## 1.0.0 (2026-12-14)
- First public release.
- 13 skills: `/monch-arch:init`, `next`, `feature`, `add`, `explain`, `review`, `ready`, `evolve`, `revisit`, `adr`, `status`, plus the model-invoked `patterns` and `guardian` skills.
- 9 agents: solution-architect, domain-modeler, integration-engineer, api-designer, security-engineer, sre, test-engineer, evolution-advisor, architecture-reviewer.
- Pattern catalog: 106 patterns, 7 stacks (A–F, S), lifecycle with 6 phases, growth thresholds.
- Profiles: Python (Django, FastAPI, Flask), TypeScript (NestJS, Express/Fastify, Next.js), PHP (Laravel, Symfony), Java (Spring), .NET, Go, AWS (Lambda, ECS/EKS), GCP (Cloud Run functions, Cloud Run/GKE).
- Hooks: session guidance and doubts, prompt-level doubt detection, post-edit guardrails.
- Engine: metrics, 26 growth rules, 10 doubt types, lifecycle evaluation, dependency/conflict resolver.
