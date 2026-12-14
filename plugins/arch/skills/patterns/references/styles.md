# Architecture styles

Choose one style per deployable. Every other pattern serves the style.

## Decision guide
| Driver | Layered | Modular monolith | Microservices | Serverless |
|---|---|---|---|---|
| Teams | 1 | 1–4 | 4+ with independent cadence | any, low ops capacity |
| Domain complexity | low | medium–high | high, well-understood boundaries | event or glue heavy |
| Independent deploy/scale | no | no | yes | per function |
| Ops maturity needed | low | low | high (platform, tracing, on-call per service) | medium (cloud-native skills) |
| Cost of being wrong | low | low (extract later) | high (merging services is painful) | medium |

**Default: a modular monolith with hexagonal modules.** It keeps the boundaries that microservices give you, without the cost of distribution. Each module can be extracted later with a Strangler Fig, as long as boundaries are enforced (facades, events, no shared tables, architecture tests).

## Layered
Controllers → services → repositories → DB. Keep services thin and avoid "anemic" models that spread rules everywhere. Growth signal to move on: several capabilities editing the same service classes, more than about 40k lines, more than about 6 developers.

## Hexagonal / Clean
- `domain/`: entities, value objects, aggregates, domain events, domain services. No framework imports.
- `application/`: use cases, ports (interfaces) for repositories, gateways and publishers. Owns transactions.
- `adapters/` (or `infrastructure/`): inbound (HTTP controllers, consumers, CLI) and outbound (DB repositories, HTTP clients, publishers) implementations.
- Composition root (the framework bootstrap) wires adapters to ports.

Dependency rule: adapters → application → domain, never the reverse.

## Modular monolith
- One module per bounded context, each internally hexagonal.
- Public API per module: a facade or service interface, plus published events. Everything else is internal.
- Data: a schema (or table prefix) per module. No cross-module joins or foreign keys. Read another module's data through its API or a local read model.
- Communication: synchronous facade calls for queries; domain events (in-process first, through an outbox once modules may become services) for reactions.
- Enforce all of this with architecture tests, plus the plugin's guardrails.

## Microservices
Each service owns one bounded context and its data. The non-negotiables come with the style:
- database per service
- outbox + idempotent consumers
- sagas for cross-service writes
- an API gateway
- health probes
- correlation ids + distributed tracing
- contract tests
- versioned APIs and events
- IaC + CI/CD per service
- least-privilege identity per service

Platforms: Kubernetes (EKS, GKE) or managed containers (ECS/Fargate, Cloud Run). Size services to a team ("you build it, you run it"); avoid nano-services. Warning sign: more services than developers.

## Event-driven
Components publish facts and react to facts. Events need a schema, a version, an id, a timestamp and a correlation id. Consumers are idempotent and tolerate reordering. Use choreography for simple reactions and orchestration (saga, workflow) when a business process needs visibility and compensation.

## Serverless
Functions (Lambda, Cloud Run functions) or scale-to-zero containers (Cloud Run) triggered by HTTP, queues, events or schedules. Use the same hexagonal discipline: the handler is an inbound adapter that calls an application use case. Group functions per bounded context into one deployable stack. Avoid synchronous function-to-function calls; coordinate with events or managed workflows. See `cloud-native.md`.

## Micro-frontends
Split the UI by team ownership (route or domain), not by technical layer. Share a design system; use a BFF per client type.
