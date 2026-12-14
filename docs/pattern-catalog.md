# Pattern catalog

Generated from `plugins/arch/catalog/` by `tools/build_catalog.py`. Do not edit by hand.

## Stacks

| Id | Stack | Style | Fits |
|---|---|---|---|
| A | Starter CRUD | layered | One small team, simple domain, internal or short-lived application. |
| B | Modular monolith + DDD (default) | modular-monolith | Most new enterprise applications: 1-4 teams, real business rules, one deployable. |
| C | Event-driven microservices | microservices | 4+ teams that need independent deploys, or contexts with very different scaling needs, plus platform maturity. Runs on Kubernetes (EKS/GKE) or managed containers (ECS/Fargate, Cloud Run). |
| D | Audit-critical (CQRS + Event Sourcing) | modular-monolith | Finance, compliance, ledgers: full history and temporal queries are business requirements. Apply to the contexts that need it, not the whole system. |
| E | Multi-tenant SaaS | modular-monolith | SaaS products serving many customers from shared infrastructure. Combine with B (or C when it grows). |
| F | Legacy modernization | modular-monolith | Replacing a legacy system step by step without a big-bang rewrite. Combine with B or C for the new side. |
| S | Serverless event-driven (AWS / GCP) | serverless | Spiky or event-triggered workloads, small ops capacity, pay-per-use economics. Group functions by bounded context; one deployable unit (stack/service) per context. |

## Architecture styles

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `clean-architecture`: Clean / Onion Architecture | Concentric layers (entities, use cases, interface adapters, frameworks) with dependencies pointing inwards. | - | active-record |
| `event-driven`: Event-Driven Architecture | Components react to published events instead of calling each other synchronously. | publish-subscribe, idempotent-consumer | distributed-transaction |
| `hexagonal`: Hexagonal (Ports and Adapters) | Domain and use cases in the centre; ports define what the core needs; adapters implement them for HTTP, DB, messaging. | - | active-record |
| `layered`: Layered (N-tier) | Presentation, application, domain and data layers; each depends only on the layer below. | - | microservices |
| `micro-frontends`: Micro-frontends | The UI is split into independently built and deployed parts owned by different teams. | - | - |
| `microservices`: Microservices | Independently deployable services, each owning one bounded context and its data. | database-per-service, distributed-tracing, correlation-id, api-gateway, health-check | shared-database, layered |
| `modular-monolith`: Modular Monolith | One deployable split into modules along bounded contexts, each with a public API and private internals. | bounded-context | - |
| `serverless`: Serverless | Functions triggered by events or HTTP, scaled and billed per invocation. | - | - |

## Domain-driven design

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `aggregate`: Aggregate | A cluster of entities and value objects changed as one consistency unit through its root. | entity, value-object | - |
| `anti-corruption-layer`: Anti-Corruption Layer | A translation layer that keeps another model (legacy or external) from leaking into yours. | - | - |
| `bounded-context`: Bounded Context | An explicit boundary inside which a domain model and its language are consistent. | - | - |
| `context-map`: Context Map | Documents relationships between bounded contexts (customer/supplier, conformist, ACL, shared kernel, open host). | bounded-context | - |
| `domain-events`: Domain Events | Facts raised by aggregates when something meaningful happened (OrderPlaced). | - | - |
| `domain-model`: Domain Model | Rich objects that combine data and behaviour and enforce business rules. | - | active-record, transaction-script |
| `domain-service`: Domain Service | Stateless domain logic that does not belong to a single aggregate. | - | - |
| `entity`: Entity | An object with identity that persists over time. | - | - |
| `shared-kernel`: Shared Kernel | A small, jointly owned model shared by two contexts. | bounded-context | - |
| `specification`: Specification | Encapsulates a business rule or query criterion as a composable object. | - | - |
| `ubiquitous-language`: Ubiquitous Language | Code, docs and conversations use the same domain terms, per context. | - | - |
| `value-object`: Value Object | An immutable object compared by value (Money, Email, DateRange) that validates itself. | - | - |

## Application patterns

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `active-record`: Active Record | An object wraps a DB row and carries its own persistence methods. | - | domain-model, hexagonal, clean-architecture, data-mapper |
| `data-mapper`: Data Mapper | Moves data between objects and the database while keeping them independent. | - | active-record |
| `dto`: Data Transfer Object | Plain objects that carry data across boundaries without behaviour. | - | - |
| `function-per-use-case`: Function per Use Case | Each serverless function implements one use case or event handler; shared domain code lives in a library or layer, not in other functions. | serverless | - |
| `mediator`: Mediator / Command Bus | Requests (commands, queries) are dispatched to handlers through one in-process bus. | - | - |
| `module-facade`: Module Facade (Published API) | Each module exposes one public API; everything else is internal. | - | - |
| `optimistic-locking`: Optimistic Offline Lock | Detects concurrent updates with a version column and rejects stale writes. | - | - |
| `repository`: Repository | A collection-like interface for loading and saving aggregates, hiding persistence. | - | - |
| `service-layer`: Service Layer | Defines the application's boundary as a set of operations that coordinate domain objects and transactions. | - | - |
| `transaction-script`: Transaction Script | Each operation is one procedure that runs the whole business transaction. | - | domain-model |
| `unit-of-work`: Unit of Work | Tracks changes during a business transaction and commits them atomically. | - | - |
| `use-case`: Use Case / Interactor | One class per application operation (PlaceOrder) with explicit input and output. | - | - |

## Data and consistency

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `api-composition`: API Composition | A composer queries several services and joins the results in memory. | - | - |
| `cache-aside`: Cache-Aside | The application reads from cache, falls back to the store and populates the cache. | - | - |
| `cdc`: Change Data Capture | Database changes are streamed from the log (e.g. Debezium) to other systems. | - | - |
| `cqrs`: CQRS | Separate models (and often stores) for commands and queries. | - | - |
| `database-per-service`: Database per Service | Each service owns its schema; others access the data only through its API or events. | - | shared-database |
| `distributed-transaction`: Distributed Transaction (2PC/XA) | A coordinator commits across several resources atomically. | - | saga, transactional-outbox, event-driven |
| `event-sourcing`: Event Sourcing | State is stored as an append-only sequence of events and rebuilt by replay. | cqrs, domain-events | - |
| `idempotent-consumer`: Idempotent Consumer / Inbox | Consumers record processed message ids so redelivered messages have no extra effect. | - | - |
| `read-model`: Read Model / Materialized View | Precomputed, query-shaped projections updated from events or CDC. | - | - |
| `saga`: Saga | A long-running business transaction across services as local steps with compensating actions (orchestrated or choreographed). | transactional-outbox, idempotent-consumer | distributed-transaction |
| `shared-database`: Shared Database | Several services read and write the same schema. | - | microservices, database-per-service |
| `snapshotting`: Snapshotting | Periodic snapshots speed up rebuilding event-sourced aggregates. | event-sourcing | - |
| `transactional-outbox`: Transactional Outbox | Events are written to an outbox table in the same transaction as the state change, then relayed to the broker. | domain-events | distributed-transaction |

## Enterprise integration

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `async-request-reply`: Asynchronous Request-Reply | Long operations return 202 with a status URL or a callback. | - | - |
| `claim-check`: Claim Check | Stores a large payload externally and sends only a reference. | - | - |
| `competing-consumers`: Competing Consumers | Several consumers read one queue to scale processing. | idempotent-consumer | - |
| `dead-letter-channel`: Dead Letter Channel | Messages that repeatedly fail are moved aside for inspection and replay. | - | - |
| `message-router`: Content-Based Router | Routes messages to channels based on their content. | - | - |
| `message-translator`: Message Translator | Converts between message formats or models. | - | - |
| `point-to-point`: Point-to-Point Channel | Each message is consumed by exactly one receiver. | - | - |
| `process-manager`: Process Manager | A stateful component routes a message through steps decided at runtime. | - | - |
| `publish-subscribe`: Publish-Subscribe Channel | One message is delivered to every interested subscriber. | - | - |
| `scatter-gather`: Scatter-Gather | Broadcasts a request and aggregates the replies. | - | - |
| `splitter-aggregator`: Splitter / Aggregator | Splits a composite message and later recombines the results. | - | - |
| `workflow-orchestration`: Managed Workflow Orchestration | A managed state machine (AWS Step Functions, GCP Workflows) coordinates steps, retries, timeouts and compensations. | - | - |

## API and edge

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `api-gateway`: API Gateway | Single entry point that routes, authenticates, rate-limits and aggregates requests to backends. | - | - |
| `api-versioning`: API Versioning | Explicit versions and deprecation policy for public APIs and events. | - | - |
| `bff`: Backend for Frontend | A dedicated backend per client type (web, mobile, partner) that shapes APIs for it. | - | - |
| `cursor-pagination`: Cursor Pagination | Pages through large collections with stable cursors instead of offsets. | - | - |
| `idempotency-key`: Idempotency Key | Clients send a unique key so retried requests are executed once. | - | - |
| `service-discovery`: Service Discovery | Services find each other through a registry or platform DNS instead of hard-coded addresses. | microservices | - |
| `sidecar`: Sidecar / Service Mesh | Cross-cutting networking (mTLS, retries, telemetry) runs beside each service. | microservices | - |
| `storage-first-api`: Storage-First API | The API gateway writes requests straight to a queue, bus or table; functions process them asynchronously. | async-request-reply | - |
| `strangler-fig`: Strangler Fig | Gradually replace a legacy system by routing features one by one to new code. | anti-corruption-layer | - |

## Resilience

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `bulkhead`: Bulkhead | Isolates resources (pools, threads) per dependency so one failure cannot exhaust all. | - | - |
| `circuit-breaker`: Circuit Breaker | Stops calling a failing dependency for a while and fails fast. | timeout | - |
| `cold-start-mitigation`: Cold-Start Mitigation | Keeps latency-critical functions warm or fast to start (provisioned concurrency, min instances, small packages, SnapStart). | serverless | - |
| `fallback`: Fallback | Returns a degraded but useful response when a dependency fails. | - | - |
| `health-check`: Health Check Endpoints | Liveness and readiness endpoints for orchestrators and load balancers. | - | - |
| `queue-load-leveling`: Queue-Based Load Leveling | A queue between producer and consumer absorbs bursts. | - | - |
| `rate-limiter`: Rate Limiter | Limits request rates per client, tenant or dependency. | - | - |
| `retry`: Retry with Backoff and Jitter | Retries transient failures with exponential backoff, jitter and a cap. | timeout | - |
| `timeout`: Timeout | Every remote call has an explicit upper bound. | - | - |

## Security and multi-tenancy

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `abac`: Attribute-Based Access Control / Policy as Code | Decisions use attributes of user, resource and context, often via OPA or Cedar. | - | - |
| `audit-log`: Audit Log | Append-only record of who did what, when, to which resource. | - | - |
| `least-privilege-iam`: Least-Privilege IAM per Function/Service | Each function or service has its own identity with only the permissions it needs. | - | - |
| `multi-tenancy`: Multi-Tenancy (silo / pool / bridge) | One system serves many customers with a chosen isolation model. | tenant-context | - |
| `oauth2-oidc`: OAuth2 / OpenID Connect | Delegated authentication with an identity provider and short-lived tokens. | - | - |
| `rbac`: Role-Based Access Control | Permissions are granted to roles; users get roles. | - | - |
| `row-level-security`: Row-Level Security | The database enforces tenant or ownership filters on every row. | tenant-context | - |
| `secrets-management`: Secrets Management | Secrets live in a vault/KMS, are injected at runtime and rotated. | - | - |
| `tenant-context`: Tenant Context Propagation | The current tenant travels with every request, job and message and scopes every query. | - | - |
| `valet-key`: Valet Key | Clients get time-limited, scoped tokens (pre-signed URLs) to access storage directly. | - | - |

## Observability

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `correlation-id`: Correlation ID | A request id is propagated through calls, messages and logs. | - | - |
| `distributed-tracing`: Distributed Tracing (OpenTelemetry) | Spans across services show where time goes and where errors start. | correlation-id | - |
| `metrics-red`: RED / USE Metrics | Rate, errors, duration per endpoint; utilisation, saturation, errors per resource. | - | - |
| `slo`: SLOs and Error Budgets | Explicit reliability targets drive alerting and release decisions. | metrics-red | - |
| `structured-logging`: Structured Logging | Logs are JSON with consistent fields (level, service, trace_id, tenant). | - | - |

## Delivery

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `canary-release`: Canary / Blue-Green Release | New versions get a small share of traffic or run side by side before full switch. | health-check | - |
| `expand-contract`: Expand / Contract Migrations | Schema changes are split into backward-compatible steps. | - | - |
| `externalized-config`: Externalized Configuration | Configuration lives outside the build artifact, per environment. | - | - |
| `feature-flags`: Feature Flags | Behaviour toggled at runtime for gradual rollout, experiments and kill switches. | - | - |
| `infrastructure-as-code`: Infrastructure as Code / GitOps | Environments are declared in versioned code and applied automatically. | - | - |
| `twelve-factor`: Twelve-Factor App | Config in env, stateless processes, disposability, dev/prod parity. | - | - |

## Testing

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `architecture-tests`: Architecture Tests | Automated tests enforce layer and module rules (ArchUnit, NetArchTest, dependency-cruiser, import-linter). | - | - |
| `contract-testing`: Contract Testing | Consumer-driven contracts verify APIs and events between independently deployed parts. | - | - |
| `test-pyramid`: Test Pyramid | Many fast unit tests, fewer integration tests, few end-to-end tests. | - | - |
| `testcontainers`: Integration Tests with Real Infrastructure | Tests run against real databases and brokers in containers. | - | - |

## Building blocks

| Pattern | Summary | Requires | Conflicts |
|---|---|---|---|
| `adapter`: Adapter | Wraps an external API to match the interface (port) you need. | - | - |
| `chain-of-responsibility`: Chain of Responsibility / Pipeline | A request passes through a chain of handlers (middleware). | - | - |
| `decorator`: Decorator | Adds behaviour (caching, logging, retry) around an object without changing it. | - | - |
| `factory`: Factory | Encapsulates creation of complex objects or aggregates. | - | - |
| `observer`: Observer | Objects subscribe to changes of another object. | - | - |
| `strategy`: Strategy | Interchangeable algorithms behind one interface. | - | - |
