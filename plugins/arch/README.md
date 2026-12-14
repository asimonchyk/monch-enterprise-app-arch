# arch: Enterprise Architecture Patterns for Claude Code

A Claude Code plugin that guides developers through the whole life of an enterprise application:
- inception and stack choice
- a walking skeleton
- feature delivery inside bounded contexts
- production hardening and release
- long-term evolution

It combines a composable catalog of 106 patterns (with requires/conflicts rules), architecture guardrails on every edit, and a growth advisor. The advisor raises doubts when the assumptions behind recorded decisions (team size, load, tenancy, compliance, deployment needs) stop matching reality.

It supports Python (Django, FastAPI, Flask), TypeScript (NestJS, Express, Next.js), PHP (Laravel, Symfony), Java, .NET and Go, and microservices and serverless on AWS and GCP.

Start with `/monch-arch:init`, then use `/monch-arch:next` whenever you wonder what to do. Full documentation: see the repository README.
