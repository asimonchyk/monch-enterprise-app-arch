---
description: Enterprise architecture pattern catalog and composition rules - 100+ patterns (architecture styles, DDD, PoEAA, data consistency, enterprise integration, API, resilience, security and multi-tenancy, observability, delivery, testing, microservices, serverless) with requires/conflicts/complements, stacks, and recipes for Python, TypeScript, PHP, Java, .NET, Go, AWS and GCP. Use when choosing, combining, or implementing architecture patterns, or mapping a problem to patterns.
user-invocable: false
---

# Pattern catalog

Data: `${CLAUDE_PLUGIN_ROOT}/catalog/`
- `patterns/*.yaml`: one pattern each, with summary, use_when, avoid_when, requires, complements, conflicts, owner_agent, detect, verification and reference
- `stacks.json`: proven combinations:
  - A: starter CRUD
  - B: modular monolith + DDD (the default)
  - C: event-driven microservices
  - D: audit-critical CQRS/ES
  - E: multi-tenant SaaS
  - F: legacy modernization
  - S: serverless on AWS/GCP
- `profiles/*.json`: languages (python, typescript, php, java, dotnet, go) and platforms (aws, gcp). Each has frameworks, layout, domain-forbidden imports, the architecture-test tool, and a pattern → library or managed-service map.
- `lifecycle.json` and `growth.json`: phases and growth thresholds.

Engine helpers (`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"`): `list`, `show <id>`, `resolve <ids>`, `stacks [id]`, `detect`.
Query the catalog through these helpers, not by reading its files: `show` adds the libraries for this project's stack, and `resolve` gives dependencies, conflicts, verification points and the exact reference and recipe files to read. Never read `catalog.json` (a generated 64 KB index of the same data). Read only the references and recipes `resolve` names, or the one row of the tables below that fits.

## Composition rules
1. **Choose one style first.** Every other pattern serves it. Growth path: Layered → Modular monolith → (selectively) Microservices or Serverless. Never skip straight to distribution without the drivers: teams, independent deploys, or different scaling needs.
2. **Respect `requires`.** Some patterns don't work without others:
   - saga requires outbox and an idempotent consumer
   - microservices require a database per service, tracing, a gateway and health checks
   - retry requires a timeout and idempotency
   - event sourcing requires CQRS
3. **Respect `conflicts`.** Some pairs don't mix:
   - Active Record with a rich domain model
   - a shared DB with microservices
   - 2PC with sagas
   
   Frameworks bring defaults: Django ORM and Eloquent are Active Record, and NestJS CQRS and Symfony Messenger are mediators. Keep Active Record in adapters for rich contexts, or accept it for CRUD contexts and record that in an ADR.
4. **Scope expensive patterns.** Apply CQRS/ES, sagas and multi-tenancy silos to the contexts that need them, not the whole system.
5. **Cross-cutting patterns apply everywhere:** security, resilience, observability, delivery.
6. **Every significant pattern gets an ADR** with its assumptions, so the plugin can question it later.

## Problem → patterns (quick map)
| Problem | Patterns |
|---|---|
| Events lost or sent for rolled-back data | transactional-outbox, idempotent-consumer, dead-letter-channel |
| Business transaction across contexts or services | saga (+ workflow-orchestration on AWS/GCP), process-manager |
| Duplicate charges or orders on retries | idempotency-key, idempotent-consumer, retry + timeout |
| One slow dependency takes everything down | timeout, circuit-breaker, bulkhead, fallback, queue-load-leveling |
| Complex query screens slow down writes | cqrs, read-model, cdc |
| Full history or audit required | event-sourcing (scoped), audit-log |
| Legacy system to replace | strangler-fig, anti-corruption-layer, cdc, contract-testing |
| Many customers on one deployment | multi-tenancy, tenant-context, row-level-security, rate-limiter |
| Modules entangled | bounded-context, module-facade, domain-events, architecture-tests |
| Can't tell where a request failed | correlation-id, structured-logging, distributed-tracing |
| Large file uploads through the API | valet-key, claim-check |
| Spiky ingestion | storage-first-api, queue-load-leveling, competing-consumers |
| Serverless functions calling each other | workflow-orchestration, publish-subscribe |
| Slow serverless endpoints | cold-start-mitigation |

## References (read before implementing)
| Topic | File |
|---|---|
| Styles | `references/styles.md` |
| DDD | `references/ddd.md` |
| Application patterns | `references/application.md` |
| Data and consistency | `references/data-consistency.md` |
| Integration (EIP) | `references/integration.md` |
| API and edge | `references/api-edge.md` |
| Resilience | `references/resilience.md` |
| Security and tenancy | `references/security-tenancy.md` |
| Observability | `references/observability.md` |
| Delivery | `references/delivery.md` |
| Testing | `references/testing.md` |
| GoF building blocks | `references/building-blocks.md` |
| Microservices and serverless | `references/cloud-native.md` |

Language and platform recipes are in `references/recipes/`: `python.md`, `typescript.md`, `php.md`, `java.md`, `dotnet.md`, `go.md`, `aws.md`, `gcp.md`.
