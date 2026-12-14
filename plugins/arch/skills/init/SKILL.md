---
description: Start or adopt an enterprise application architecture. Interviews the developer for architecture drivers, cuts bounded contexts, proposes a stack with alternatives, writes ARCHITECTURE.md, ADRs and .arch/arch.json, and scaffolds modules for the detected language and framework. Use when a project has no .arch/arch.json, or the developer asks to set up, design or adopt an architecture.
argument-hint: "[short description of the application]"
---

# /monch-arch:init: Inception

You lead the developer through the **Inception** phase. The result is a recorded architecture that the plugin can guard and question later: drivers (assumptions), bounded contexts, a stack, and ADRs.

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (below: `ARCH`). The pattern catalog lives in `${CLAUDE_PLUGIN_ROOT}/catalog/`, and the `patterns` skill explains how to use it.

## 0. Look before asking
Run these in one go and read the output:
- `ARCH doctor`
- `ARCH detect`: languages, frameworks and cloud platforms, each with layout conventions, native patterns, and the architecture-test tool to use.
- `ARCH metrics --fresh` if there is existing code. This is the adoption case: you describe what already exists, you are not designing on a blank page.
- Read any README, existing docs and `docs/adr/`.

If `.arch/arch.json` already exists, stop. Tell the developer what is recorded and suggest `/monch-arch:next` or `/monch-arch:revisit`.

## 1. Interview (one round, max 6 questions)
Use AskUserQuestion when available, with multiple-choice options plus "Other". Skip any question the code or $ARGUMENTS already answers. Collect:
1. **Purpose**: what the system does, for whom, and the 3–5 key use cases.
2. **Teams**: how many teams or developers now and in 12 months. Decide `teams` and `active_contributors` drivers with `revisit_if` thresholds.
3. **Load**: expected peak load (requests/s, events/s, data volume) and its shape (steady or spiky). Gives `peak_rps` and `load_profile`.
4. **Tenancy and compliance**: single customer or SaaS; GDPR, PCI, HIPAA, SOX, audit history, data residency. Gives `tenancy` and `compliance`.
5. **Deployment**: target platform (VM, Kubernetes, AWS, GCP, serverless), whether parts must deploy or scale independently, and ops capacity. Gives `platform`, `deploy_independence` and `ops_capacity`.
6. **Integrations and latency**: legacy systems, third parties, messaging needs, latency targets. Gives `integrations`, `messaging` and `latency`.

If the developer doesn't know an answer, record your best assumption with `source: "assumed"`. Assumptions are exactly what the plugin re-checks later.

## 2. Bounded contexts
Delegate to the `domain-modeler` agent with the use cases. You want 2–7 contexts, each with:
- a name
- a responsibility (one line)
- core aggregates
- an owner
- a path in the repository that follows the profile layout from `ARCH detect`
- its relationships (context map)

For existing code, map contexts to the folders that already exist, and name the places where the code fights the boundaries.

## 3. Choose the stack
Run `ARCH stacks` and pick a stack from the drivers:
- A: tiny or CRUD
- B: default
- C: 4+ teams that deploy independently
- D: audit history required
- E: multi-tenant SaaS (combine with B or C)
- F: legacy replacement
- S: serverless on AWS or GCP

Present the recommendation in this shape:

```
Recommendation: <stack> because <drivers that decided it>
Considered:     <alt 1>: rejected because ...; <alt 2>: rejected because ...
Revisit when:   <driver> reaches <threshold>   (these become revisit_if)
Framework fit:  <notes from ARCH detect, e.g. "Laravel's Eloquent is Active Record: keep it in Infrastructure for rich contexts">
```

Wait for the developer's confirmation or corrections. Never pick microservices (C) for fewer than about 4 teams without explicitly stating the cost. Never pick event sourcing (D) for the whole system when only one context needs history.

## 4. Write the records
1. `ARCH state init --name "<name>" --stack <id>` creates `.arch/arch.json` with the detected profile and the stack's patterns.
2. Edit `.arch/arch.json` directly:
   - `project.description`
   - `contexts`: `[{name, path, owner, responsibility, public: [optional public folders]}]`
   - `drivers`: `{key: {value, revisit_if, source: "developer"|"assumed", recorded: "<today>", note}}`. Every driver that influenced the stack choice needs a `revisit_if`.
3. Write `ARCHITECTURE.md` from `${CLAUDE_PLUGIN_ROOT}/templates/ARCHITECTURE.md`: purpose, drivers table, context map (a Mermaid diagram), layer rules for the profile, and the chosen patterns.
4. Write the ADRs from `${CLAUDE_PLUGIN_ROOT}/templates/adr.md`:
   - ADR-0001: style and stack
   - one ADR per significant choice: tenancy model, messaging, platform
   
   Each ADR has **Assumptions** and **Revisit if** sections. Register each one:
   `ARCH decision add --id ADR-0001 --title "..." --file docs/adr/0001-....md --kind style --patterns modular-monolith,hexagonal --assumes teams,deploy_independence,peak_rps`
5. `ARCH state validate`, then fix any errors.
6. `ARCH baseline` records today's size and team as the baseline for future doubts.

## 5. Scaffold (ask first)
Offer to create the module skeleton for every context, using the profile layout:
- Python: packages with `domain/`, `application/`, `adapters/`
- TypeScript: `src/modules/<ctx>/` with an `index.ts` public API
- PHP: `src/<Ctx>/{Domain,Application,Infrastructure}` with PSR-4

Also set up the profile's architecture-test tool (import-linter, dependency-cruiser, Deptrac, ArchUnit…) with rules that mirror `.arch/arch.json`. Follow `${CLAUDE_PLUGIN_ROOT}/skills/patterns/references/recipes/<language>.md`. Then run `ARCH check`.

## 6. Hand over
If the inception items are done (`ARCH next`), move to the next phase with `ARCH phase foundation`. Finish with:
- the files created
- the stack in one line
- the 3 drivers most likely to change, with their revisit thresholds
- the next step from `ARCH next`

Commit nothing unless asked.
