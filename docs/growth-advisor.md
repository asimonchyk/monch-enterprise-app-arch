# Growth advisor and doubts

The engine (`plugins/arch/scripts/arch.py`) measures the repository and compares what it finds with what `.arch/arch.json` says. Two kinds of output come out of that.

A **doubt** means a recorded *assumption* no longer matches reality. Each doubt points to the decisions (ADRs) built on that assumption, and the developer has to choose: revisit the decision, or acknowledge that it still holds.

A **recommendation** means the *structure* no longer fits how big the application is or how it's used. Recommendations are only advice, and you can dismiss one for N days.

Both are computed at session start, on `/monch-arch:next`, `/monch-arch:evolve` and `/monch-arch:review`, and from the shell with `arch.py doubts` and `arch.py advise`. Results are cached, so the repository is scanned at most once per `cache_hours` or per new commit.

## What is measured
| Metric | Source |
|---|---|
| Source files, non-empty lines per language and per context | file walk (skips vendor, node_modules, build output) |
| Imports between contexts, cycles, rule violations | import parser per language profile |
| Active contributors, commits per context, co-change between contexts | `git log` (90 / 180 days) |
| Teams | `CODEOWNERS` team handles |
| Deployables | Dockerfiles, serverless.yml |
| Serverless functions | SAM/CloudFormation, CDK, Terraform, serverless.yml, Functions Framework |
| Signals | broker/queue usage, HTTP clients, tenant identifiers, compliance terms (GDPR, PII, PCI, HIPAA, SOX, residency), function-to-function invokes |
| Patterns present in code | `detect` regexes from the catalog, plus architecture-test config files |

The scan has a time limit (`scan_budget_seconds`). If it runs out of time, the results are marked as partial.

## Doubts
| Id | Raised when |
|---|---|
| `driver:<key>` | a driver's `revisit_if` condition is true for the observed value (`teams`, `active_contributors`, `deployables`, `loc`, …) |
| `driver:tenancy` | tenancy recorded as single, but tenant identifiers appear in ≥ `tenant_signal_files` files |
| `driver:messaging` | messaging recorded as not needed, but broker or queue code appears |
| `driver:deploy_independence` | recorded as false, but ≥ 2 deployables exist |
| `driver:compliance` | the code mentions regulated data categories that aren't recorded |
| `baseline:loc`, `baseline:contributors` | size or team grew ≥ 2× since the baseline |
| `drift:style` | a monolith with ≥ 3 deployables; microservices with 1 deployable; serverless with containers and no functions |
| `drift:serverless` | ≥ 5 functions, but no decision includes serverless |
| `drift:profile:<lang>` | a language, framework or cloud appears that the recorded profile doesn't cover |
| `review:<ADR>` | an ADR's `review_by` date has passed |

The **prompt hook** watches the conversation too. If your message mentions teams, scale, tenancy, compliance, deployment, messaging, integrations, latency or availability, Claude is given the recorded drivers and decisions that relate to it. When the message changes an assumption, Claude is told to raise the doubt before doing anything else.

The **post-edit hook** speaks up (once per session) when an edit adds broker usage without an outbox, tenant identifiers while tenancy is recorded as single, or compliance terms that aren't recorded.

To resolve a doubt:
- `/monch-arch:revisit <ADR|driver>` → update drivers (`arch.py driver set`), and possibly write a superseding ADR
- or `arch.py ack <doubt-id> --note "why it still holds" [--days N]`. The doubt reopens if the observed value changes.

## Recommendations
| Id | Recommendation | Trigger (defaults in `catalog/growth.json`) |
|---|---|---|
| G01 | Record the architecture | no `.arch/arch.json` and ≥ 30 source files |
| G02 | Layered → modular monolith | style layered and (≥ 40k lines, > 4 contexts, or ≥ 6 contributors) |
| G03 | Context too large | ≥ 30k lines or ≥ 40% of the code |
| G04 | Boundary leaks | imports of another context's internals |
| G04b | Layer leaks | the domain imports frameworks; inward dependencies broken |
| G05 | Cyclic dependency between contexts | an import cycle |
| G06 | Change coupling | two contexts change together in ≥ 35% of commits (≥ 15 commits) |
| G07 | God files | ≥ 3 files of ≥ 1000 lines |
| G08 | Events without outbox / non-idempotent consumers | broker usage, and no outbox or inbox in the code |
| G09 | Remote calls without circuit breakers | HTTP clients in ≥ 5 files |
| G10 | Distributed flows without tracing | ≥ 2 deployables, a broker, functions, or a distributed style |
| G11 | Tenancy without isolation | tenant ids in ≥ 10 files, no tenant context |
| G12 | No architecture tests | contexts recorded, no ArchUnit/import-linter/dependency-cruiser/Deptrac/... |
| G13 | Extraction candidate | modular monolith, ≥ 12 contributors, a context with ≥ 40 commits and ≤ 15% co-change |
| G14 | Premature distribution | microservices with ≤ 5 contributors and ≥ 4 deployables |
| G15 | Undeclared significant patterns | e.g. event sourcing or a saga in code without an ADR |
| G16 | Declared, not found | declared patterns with no trace in code after foundation |
| G17 | No ADRs | no decisions recorded |
| G18 | Undeclared serverless | ≥ 3 functions, no serverless decision |
| G19 | Function sprawl | ≥ 50 functions, or ≥ 25 per context |
| G20 | Sync function chains | Lambda invokes or function-to-function HTTP |
| G21 | Cold starts vs latency | latency driver recorded, no cold-start mitigation |
| G22 | Shared IAM | no per-function identities detected |
| G23 | No contract tests | microservices or ≥ 3 deployables |
| G24 | Synchronous-only services | many HTTP clients, no messaging |

A pattern counts as implemented if it's found in code or you confirm it with `arch.py implemented <ids>`. Only *declaring* a pattern (planning it) won't silence a recommendation.

## Tuning
Override any threshold in `.arch/arch.json`:

```json
"thresholds": { "context_max_loc": 50000, "split_contributors": 20, "cache_hours": 4 }
```

To dismiss a recommendation: `arch.py dismiss G07-god-files --days 180`.
