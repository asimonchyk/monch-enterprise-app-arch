# monch-enterprise-app-guide: an architecture co-pilot for Claude Code

`monch-arch` is a Claude Code plugin that helps you build an enterprise application, from the first design session through years of growth.

It walks you through each phase: inception, foundation, feature delivery, hardening, release and evolution. Whenever you're unsure what comes next, `/monch-arch:next` tells you.

Patterns come from a catalog of 106, each with *requires* and *conflicts* rules, so you can't combine two that don't fit together. There are also 7 ready-made stacks to start from.

Every edit Claude makes is checked against your layer and module boundaries.

Decisions are recorded together with the assumptions behind them: team size, load, tenancy, compliance, deployment needs. If the repository or something you say shows that an assumption has stopped being true, the plugin points it out and offers to revisit the decision.

As the app grows, the plugin tracks size, coupling, cycles, contributors, deployables, functions, and signs of messaging, tenancy and compliance. From that it suggests the next architectural move, and it will also tell you when it's too early to split into services.

Supported stacks:
- Python (Django, FastAPI, Flask)
- TypeScript (NestJS, Express/Fastify, Next.js)
- PHP (Laravel, Symfony)
- Java/Kotlin (Spring Boot), C#/.NET, Go
- AWS and GCP, for microservices (EKS/ECS/Cloud Run/GKE) and serverless (Lambda/Cloud Run functions)

```
you >        /monch-arch:init order management for B2B wholesalers, FastAPI, on AWS
monch-arch> 6 questions → drivers recorded → 4 bounded contexts → Stack B (modular monolith + DDD)
            ADR-0001..0003 written, modules scaffolded, import-linter rules generated
...three months later...
monch-arch> Doubt: ADR-0001 assumed 1–2 teams (revisit at 4). Git shows 14 active contributors and
            CODEOWNERS lists 4 teams. Shall we revisit the module/deployment strategy? (/monch-arch:revisit ADR-0001)
```

---

## Install

You need Claude Code, Python 3.9+ on your `PATH` as `python3`, and git (optional, used for growth metrics).

In Claude Code:

```
/plugin marketplace add OWNER/monch-enterprise-app-guide
/plugin install monch-arch@monch-enterprise-app-guide
```

Or from your shell:

```bash
claude plugin marketplace add OWNER/monch-enterprise-app-guide
claude plugin install monch-arch@monch-enterprise-app-guide
```

> Replace `OWNER` with the GitHub user or organization that hosts this repository.

To try it from a local clone without installing: `claude --plugin-dir ./plugins/arch`.

Optional settings (`/plugin configure monch-arch@monch-enterprise-app-guide`):

| Option | Values | Default | Effect |
|---|---|---|---|
| `guardrails` | `block`, `warn`, `off` | `block` | What happens when an edit breaks an architecture rule |
| `advisor` | `session`, `manual` | `session` | Show new growth recommendations at session start (at most once a day), or only on `/monch-arch:evolve` |

The first time a command runs the engine (`python3 …/scripts/arch.py`), Claude Code asks for permission. Pick "always allow" so it doesn't ask every time.

---

## Quick start

| You want to… | Type |
|---|---|
| Start a new app, or adopt an existing one | `/monch-arch:init <one-line description>` |
| Know what to do next | `/monch-arch:next` |
| Build a feature inside the architecture | `/monch-arch:feature <description>` |
| Add a pattern (with dependencies and conflict checks) | `/monch-arch:add <pattern or problem>` |
| Understand a pattern in *your* code | `/monch-arch:explain <pattern>` |
| Get an independent architecture review | `/monch-arch:review [path]` |
| Check production readiness | `/monch-arch:ready` |
| See how to evolve a growing app | `/monch-arch:evolve` |
| Reconsider a decision when something changed | `/monch-arch:revisit <ADR-id or driver>` |
| Record a decision | `/monch-arch:adr <title>` |
| See a one-screen summary | `/monch-arch:status` |

You don't need to memorize these. Just talk normally ("we just signed three customers who'll share one instance"). The plugin passes Claude the recorded assumptions that apply, so Claude can raise the doubt and point you to the right command.

---

## How it works

```
             ┌──────────────── your repository ────────────────┐
             │  .arch/arch.json   drivers · contexts · stack ·  │
             │                    decisions · patterns · phase  │
             │  ARCHITECTURE.md   docs/adr/*.md                 │
             └──────────────▲───────────────────┬───────────────┘
                            │ records           │ reads
  /monch-arch:* skills ───────────┤                   ▼
  9 agents (architect,      │         scripts/arch.py (stdlib Python)
  domain modeler, SRE, …)   │         metrics · guardrails · doubts ·
                            │         growth advisor · lifecycle
                            │                   │
  hooks: SessionStart ──────┴─ phase, next step, open doubts, new recommendations
         UserPromptSubmit ──── "this message may change driver X used by ADR-Y"
         PostToolUse ───────── blocks edits that break layer/boundary rules;
                               notes new broker / tenant / compliance usage
```

### Lifecycle
| Phase | Goal | Driven by |
|---|---|---|
| Inception | Drivers, bounded contexts, stack, first ADRs | `/monch-arch:init` |
| Foundation | Walking skeleton: modules, CI, architecture tests, auth, logging, health, migrations | `/monch-arch:next`, `/monch-arch:add` |
| Delivery | Features designed against the contexts; reliable messaging; integration and contract tests | `/monch-arch:feature`, `/monch-arch:review` |
| Hardening | Resilience, security, threat model, tracing, metrics, load test, backups, runbooks | `/monch-arch:ready` |
| Release | Gradual rollout, SLOs, rollback, on-call | `/monch-arch:ready` |
| Evolution | Growth advisor, doubts, decision revisits (loops back to Delivery) | `/monch-arch:evolve`, `/monch-arch:revisit` |

Items are ticked off based on evidence: files, patterns found in your code, recorded state, or your own confirmation (`/monch-arch:next done hardening.load-test`). See [docs/lifecycle.md](docs/lifecycle.md).

### Doubts: when circumstances change
Each decision lists the drivers it depends on:

```json
"drivers":   { "teams": { "value": 2, "revisit_if": ">= 4", "source": "developer" },
               "tenancy": { "value": "single", "revisit_if": "changed" } },
"decisions": [ { "id": "ADR-0001", "title": "Modular monolith", "assumes": ["teams", "deploy_independence"] } ]
```

The plugin raises a doubt when:
- a measured value crosses `revisit_if`: active contributors, CODEOWNERS teams, deployables, tenant identifiers, broker usage, compliance terms
- the code drifts from the recorded style (containers multiplying in a "monolith", functions appearing without a decision)
- the codebase or team has grown about 2× since the baseline
- a new language, framework or cloud appears
- an ADR's review date passes
- you say something that touches a recorded driver ("we'll be 4 teams next quarter")

You then have two choices. Revisit the decision with `/monch-arch:revisit`, which may end in a new ADR and a migration plan. Or confirm that it still holds: the doubt is acknowledged and only comes back if the observation changes. See [docs/growth-advisor.md](docs/growth-advisor.md).

### Guardrails
After every `Write`/`Edit`, the engine parses the file's imports (Python, TypeScript/JavaScript with tsconfig aliases, PHP with composer PSR-4, Java/Kotlin, C#, Go) and checks:
- **domain-purity**: the domain layer imports no framework, ORM, HTTP, messaging or cloud SDK (per language and framework profile)
- **layer-direction**: the domain doesn't depend on application or adapters, and application doesn't depend on adapters
- **context-boundary**: a context uses another only through its public API (`index.ts`, `public/`, `Contracts/`, `facade`, `events`, …)

In `block` mode, Claude has to fix the violation or ask you for an exception, which gets recorded. You can run the same check in CI with `python3 plugins/arch/scripts/arch.py check --strict` (or vendor the script), next to your language's architecture-test tool, which `/monch-arch:init` sets up.

---

## Stacks
| Id | Stack | Use when |
|---|---|---|
| A | Starter CRUD (layered) | 1 team, simple domain |
| **B** | **Modular monolith + DDD** (default) | most new enterprise apps, 1–4 teams |
| C | Event-driven microservices | 4+ teams with independent deploys, different scaling needs; on EKS/ECS/GKE/Cloud Run |
| D | CQRS + Event Sourcing (scoped) | audit history is a business requirement |
| E | Multi-tenant SaaS (with B or C) | many customers on shared infrastructure |
| F | Legacy modernization | Strangler Fig + ACL + CDC |
| S | Serverless event-driven | spiky or event loads, low ops capacity; on AWS Lambda/Step Functions/EventBridge or GCP Cloud Run functions/Workflows/Pub/Sub |

The full catalog is in [docs/pattern-catalog.md](docs/pattern-catalog.md).

## Languages, frameworks and clouds
The plugin detects profiles from `pyproject.toml`, `requirements.txt`, `package.json`, `composer.json`, `pom.xml`, `*.csproj`, `go.mod`, `serverless.yml`, SAM/CDK files, Terraform providers, `app.yaml`, `cloudbuild.yaml` and `firebase.json`. A profile tells the plugin:
- how to parse imports and map folders to contexts
- which imports the domain may not use
- the framework's built-in patterns (for example, Eloquent and the Django ORM are Active Record; NestJS CQRS and Symfony Messenger are mediators)
- which architecture-test tool to configure
- which library or managed service implements each pattern (for example, outbox → Symfony Messenger Doctrine transport, or DynamoDB Streams + EventBridge Pipes, or Datastream + Pub/Sub)

Adding a language, framework or cloud takes one JSON profile and one recipe file. See [docs/profiles.md](docs/profiles.md).

---

## Example conversations
[docs/conversations.md](docs/conversations.md) has full walkthroughs:
- a new FastAPI app on AWS
- adopting a Laravel monolith
- a NestJS feature that needs a saga
- a doubt when customers start sharing an instance
- growth from a monolith to selected services
- serverless sprawl on GCP
- a production-readiness review

## Engine CLI
You can also run everything the plugin does from your shell:

```bash
ARCH="python3 ~/.claude/plugins/…/arch/scripts/arch.py"   # or plugins/arch/scripts/arch.py in a clone
$ARCH doctor        # installation and state check
$ARCH next          # lifecycle guidance
$ARCH doubts        # assumptions that no longer hold
$ARCH advise        # growth recommendations
$ARCH check --strict  # architecture rules (CI)
$ARCH resolve saga  # dependencies, conflicts, libraries for your stack
$ARCH list | show <id> | stacks [id] | detect | metrics
```

## Repository layout
```
.claude-plugin/marketplace.json     marketplace (this repo is installable directly)
plugins/arch/
  .claude-plugin/plugin.json
  skills/        /monch-arch:* commands + model-invoked "patterns" and "guardian" skills
  agents/        solution-architect, domain-modeler, integration-engineer, api-designer,
                 security-engineer, sre, test-engineer, evolution-advisor, architecture-reviewer
  hooks/         SessionStart, UserPromptSubmit, PostToolUse
  scripts/arch.py  engine (Python stdlib only)
  catalog/       patterns/*.yaml, catalog.json, stacks.json, lifecycle.json, growth.json, profiles/*.json
  templates/     ARCHITECTURE.md, adr.md
docs/            guides and generated catalog
tests/           engine tests (pytest)
tools/           build_catalog.py (validates YAML, builds catalog.json and docs)
```

## Contributing
Contributions are welcome: new patterns, profiles (languages, frameworks, clouds), growth rules and recipes. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
MIT
