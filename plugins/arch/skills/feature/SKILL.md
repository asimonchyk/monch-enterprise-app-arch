---
description: Design a new feature inside the recorded architecture before coding - which bounded contexts own it, aggregates and invariants, commands, queries and events, consistency (transaction, outbox, saga), APIs, security, tests - then implement it with guardrails. Use when the developer asks to build, add or implement a business feature in a project that has .arch/arch.json.
argument-hint: "<feature description>"
---

# /monch-arch:feature: Design, then build

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`). Feature: **$ARGUMENTS**

## 1. Context
Read `.arch/arch.json` (contexts, drivers, patterns, profile) and `ARCHITECTURE.md`. Run `ARCH doubts`. If a doubt touches this feature, raise it first.

## 2. Check whether the feature changes a driver
Does the feature introduce something the recorded drivers do not cover? Examples:
- a new tenant model
- a regulated data category
- a new integration
- real-time requirements
- a large load increase

If it does, **stop and say so**: "This feature assumes X; ADR-000N assumed Y. Do we revisit before building?" Offer `/monch-arch:revisit`.

## 3. Design (short, in the reply)
Delegate the domain modelling to the `domain-modeler` agent. Delegate integration questions to `integration-engineer`, and security questions to `security-engineer`. Then produce:

```
Feature: <name>
Owner context: <ctx>      Touches: <other contexts and how: facade call | event | none>
Model:   aggregate(s) + invariants; new value objects
Flow:    command -> aggregate -> events -> reactions (diagram for 3+ steps)
Consistency: single transaction | outbox + idempotent consumer | saga (orchestrated/choreographed)
API:     endpoints / messages, idempotency, versioning
Security: who may do it (RBAC/ABAC), tenant scoping, audit
Patterns:  existing ones reused; new ones needed (run ARCH resolve <ids>)
Tests:   unit (domain), integration (adapters with real infra), contract (if cross-deployable), architecture
Risks / open questions
```

The design must respect the recorded style. If it can only be built by breaking a rule (such as a cross-context database read), present the compliant alternatives instead.

## 4. Confirm, then build
After the developer agrees:
- Implement in vertical slices: domain first, then application, then adapters.
- Follow the language recipes in `${CLAUDE_PLUGIN_ROOT}/skills/patterns/references/recipes/`.
- The post-edit hook checks every edit. If it blocks an edit, fix the design. Never work around the rule.
- New patterns go through the `/monch-arch:add` flow (dependency and conflict check).

## 5. Record
- `ARCH feature "<name>" --contexts a,b --patterns x,y --doc <path if a design note was written>`
- Run the tests and `ARCH check <changed files>`.
- Report: what was built, which tests prove it, and any follow-ups.
