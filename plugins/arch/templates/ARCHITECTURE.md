# <Project name>: Architecture

> Maintained with the `monch-arch` Claude Code plugin. Machine-readable state: `.arch/arch.json`. Decisions: `docs/adr/`.

## Purpose
<What the system does, for whom, and why. 3–5 key use cases.>

## Drivers (assumptions)
These numbers and constraints shaped the architecture. When one changes, the decisions that depend on it are revisited.

| Driver | Value | Source | Revisit if | Used by |
|---|---|---|---|---|
| teams | 2 | developer | >= 4 | ADR-0001 |
| peak_rps | 200 | assumed | >= 2000 | ADR-0001 |
| tenancy | single | developer | changed | ADR-0002 |
| compliance | [gdpr] | developer | changed | ADR-0003 |

## Style and stack
<Stack id and name>, <style>. Why, in one paragraph. Alternatives considered: see ADR-0001.

## Bounded contexts
| Context | Responsibility | Owner | Path | Public API |
|---|---|---|---|---|
| ordering | Take and manage orders | team-a | src/ordering | OrderingFacade, events |

```mermaid
graph LR
  ordering -- OrderPlaced --> billing
  billing -- InvoiceIssued --> ordering
  ordering -. ACL .-> legacyErp[(Legacy ERP)]
```

## Layer rules (enforced by the plugin and by architecture tests)
- `domain/`: no framework, ORM, HTTP or messaging imports.
- `application/`: depends on domain and on ports (interfaces) only.
- `adapters/` / `infrastructure/`: implement ports; the only place for frameworks and SDKs.
- Contexts use each other only through the public API (facade, contracts, events).

## Patterns in use
| Pattern | Where | ADR |
|---|---|---|
| transactional-outbox | all contexts publishing events | ADR-0004 |

## Platform
<Runtime and cloud: Kubernetes / ECS / Cloud Run / Lambda / VMs. IaC tool, CI/CD, environments.>

## Quality attributes
<Availability, latency and SLO targets, security and compliance notes.>
