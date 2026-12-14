# Example conversations

These walkthroughs follow a developer through the life of an enterprise application, from the first session onward. 🧑 is the developer and 🤖 is Claude with the `monch-arch` plugin. Claude's replies are shortened.

1. [New FastAPI app on AWS: inception](#1-new-fastapi-app-on-aws-inception)
2. [Foundation: "what's next?"](#2-foundation-whats-next)
3. [A NestJS feature that needs a saga](#3-a-nestjs-feature-that-needs-a-saga)
4. [The guardrail stops a shortcut (Laravel)](#4-the-guardrail-stops-a-shortcut-laravel)
5. [A doubt: customers start sharing an instance](#5-a-doubt-customers-start-sharing-an-instance)
6. [A doubt raised by the repository itself](#6-a-doubt-raised-by-the-repository-itself)
7. [Adopting an existing Laravel monolith](#7-adopting-an-existing-laravel-monolith)
8. [Growth: monolith to selected services](#8-growth-monolith-to-selected-services)
9. [Serverless sprawl on GCP](#9-serverless-sprawl-on-gcp)
10. [Production readiness (Symfony on Kubernetes)](#10-production-readiness-symfony-on-kubernetes)
11. [Pushing back on premature microservices](#11-pushing-back-on-premature-microservices)
12. [Explaining a pattern in your code](#12-explaining-a-pattern-in-your-code)

---

## 1. New FastAPI app on AWS: inception

```
🧑 /monch-arch:init B2B order management for wholesalers. FastAPI. We deploy on AWS.

🤖 Detected: python/fastapi. No code yet, so we're starting fresh. Six quick questions:
   1. Key use cases?          2. Teams now / in 12 months?
   3. Peak load and shape?    4. Single customer or SaaS? Any regulation?
   5. Independent deploys needed? Ops capacity?   6. Integrations / latency targets?

🧑 Ordering, pricing, invoicing, ERP sync. 1 team of 5, maybe 2 teams next year.
   ~50 req/s, spiky at month end. Single customer for now. GDPR. No independent deploys.
   Small ops team. Integrate with SAP. p95 < 300 ms on ordering.

🤖 Bounded contexts (domain-modeler):
     ordering   orders, carts, order lifecycle        src/wholesale/ordering
     pricing    price lists, discounts (supporting)   src/wholesale/pricing
     invoicing  invoices, credit notes, GDPR export   src/wholesale/invoicing
     erp-sync   ACL to SAP (generic)                  src/wholesale/erp_sync

   Recommendation: Stack B, a modular monolith with DDD, on ECS Fargate.
     Why: 1–2 teams, no independent deploys, small ops team.
     Considered: S (serverless): month-end spikes fit, but p95 < 300 ms with cold starts
                 and SAP sync jobs longer than 15 minutes argue against it.
                 C (microservices): ops cost not justified by 1–2 teams.
     Revisit when: teams >= 4 · peak_rps >= 1000 · tenancy changes · a context needs its own deploy cadence.
     Framework fit: FastAPI routers and Pydantic models stay in adapters/api; the domain uses dataclasses.

   OK to record this?

🧑 Yes.

🤖 Written:
   • .arch/arch.json (stack B, 4 contexts, 9 drivers, 2 of them assumed: peak_rps, latency)
   • ARCHITECTURE.md with the context map
   • docs/adr/0001-modular-monolith.md   (assumes teams, deploy_independence, ops_capacity)
     docs/adr/0002-ecs-fargate.md        (assumes peak_rps, platform, latency)
     docs/adr/0003-sap-acl.md            (assumes integrations)
   • Baseline recorded.
   Scaffold the modules and import-linter contracts now?

🧑 Go.

🤖 Created 4 packages with domain/application/adapters, bootstrap.py and .importlinter
   (layers + independence + pure-domain contracts). lint-imports passes.
   Phase → Foundation. Next: CI pipeline, OIDC auth, structured logging, health endpoints, migrations.
```

## 2. Foundation: "what's next?"

```
🧑 what's next?

🤖 Phase: Foundation (4/8). We're aiming for a thin, deployable skeleton with all the cross-cutting pieces in place.
     [x] Modules for every context         [x] CI builds and tests (.github/workflows/ci.yml)
     [x] Architecture tests (.importlinter) [x] Versioned migrations (alembic)
     [ ] Authentication via OIDC           → /monch-arch:add oauth2-oidc
     [ ] Structured logs + correlation ids → /monch-arch:add correlation-id
     [ ] Health endpoints                  → /monch-arch:add health-check
     [ ] One slice deployed to test env    → tell me when it's deployed
   The AWS profile maps OIDC to Cognito plus API Gateway JWT authorizers. Add it now?

🧑 Use our Keycloak instead of Cognito.

🤖 Done: authlib JWT validation in adapters/api/security.py, RBAC roles mapped from realm roles,
   authorization checked in each use case. Tests: valid, expired and wrong-audience tokens.
   Foundation 5/8.
```

## 3. A NestJS feature that needs a saga

```
🧑 /monch-arch:feature when an order is placed, reserve stock and create the invoice; if invoicing fails, release stock

🤖 Owner context: ordering. Touches inventory (event) and invoicing (event).
   Model: Order.place() raises OrderPlaced; Reservation aggregate in inventory; Invoice in invoicing.
   Consistency: spans 3 contexts → orchestrated saga PlaceOrderSaga:
     ReserveStock → CreateInvoice (pivot) ; compensation: ReleaseStock, then CancelOrder
   Needs patterns: saga → requires transactional-outbox + idempotent-consumer (arch resolve).
     Libraries for NestJS: outbox table in the same Prisma transaction + @nestjs/schedule relay;
     @nestjs/cqrs EventBus for in-module reactions only.
   Tests: happy path; invoice failure → stock released; duplicate event → single reservation.
   Build it?

🧑 Yes.

🤖 Implemented in vertical slices (domain → application → infrastructure).
   The post-edit hook flagged one edit: src/modules/ordering/application/place-order.saga.ts imported
   '@modules/inventory/domain/reservation'. I switched it to the public API (@modules/inventory).
   7 tests pass. Recorded the feature, ADR-0006 (order placement saga), and marked outbox/inbox/saga implemented.
```

## 4. The guardrail stops a shortcut (Laravel)

```
🧑 In the Order entity just use the Eloquent model to load the customer's credit limit.

🤖 [edit blocked by the monch-arch guardrail]
   src/Ordering/Domain/Order.php would import Illuminate\Database\Eloquent\Model and
   App\Customers\Infrastructure\CustomerModel:
     - domain-purity: the domain must not depend on Eloquent
     - context-boundary: ordering may only use Customers\Contracts
   Compliant options:
     a) CreditLimitProvider port in Ordering\Domain, implemented in Ordering\Infrastructure by calling
        Customers\Contracts\CustomersApi::creditLimit($customerId)   ← simplest
     b) Keep a local CustomerCredit read model in ordering, updated from CreditLimitChanged events
   Which one?

🧑 a

🤖 Done. Order::place() now takes the credit limit as a value object; the use case fetches it through the port.
   Deptrac and the plugin check are both green.
```

## 5. A doubt: customers start sharing an instance

```
🧑 Good news: from next month three more wholesalers will use the same deployment. Let's add a customer switcher to the UI.

🤖 Before I build the switcher, there's a conflict with what we recorded.
   ADR-0001 and ADR-0002 assume tenancy = single (recorded 2026-12-14). Three wholesalers sharing one
   deployment makes this a multi-tenant system. A UI switcher alone would leave every query
   one missing WHERE clause away from showing one wholesaler another's prices and invoices.
   Options:
     1. Revisit now (/monch-arch:revisit tenancy): pick an isolation model (pool + Postgres RLS is the
        cheapest at 4 tenants), add tenant context propagation, then build the switcher.
     2. Record tenancy = multi now and plan isolation for the next sprint (the risk stays open).
     3. Continue as is (not recommended).

🧑 1

🤖 /monch-arch:revisit tenancy
   Options: pool+RLS (low cost, strong with RLS) · schema per tenant (bridge) · deployment per tenant (silo).
   Recommendation: pool + RLS. Revisit at > 50 tenants or when an enterprise tier needs a silo.
   → driver tenancy = multi (revisit if: changed) · ADR-0007 "Pool multi-tenancy with RLS" supersedes ADR-0002
   → patterns added: multi-tenancy, tenant-context, row-level-security, rate-limiter
   → plan: 1) tenant_id columns + backfill  2) contextvar + middleware  3) RLS policies  4) cross-tenant tests  5) UI switcher
   Phase back to Delivery. Start with step 1?
```

## 6. A doubt raised by the repository itself

When a session starts, the plugin checks the recorded drivers against the repository:

```
🤖 Before we start, I have a doubt about one of the recorded decisions.
   ADR-0001 (modular monolith) assumed teams = 2 (revisit at >= 4). CODEOWNERS now lists 4 teams,
   and git shows 14 active contributors in the last 90 days (baseline: 5).
   That doesn't automatically mean services, but module ownership and release cadence may no longer fit.
   Want to look at it (/monch-arch:revisit ADR-0001), or should I note that it still holds?

🧑 It still holds. All four teams release together weekly and that's fine.

🤖 Noted: "teams=4 but a shared weekly release works". I'll only raise this again if the numbers change.
   I also raised the teams driver's revisit threshold to >= 6 and recorded today's baseline.
```

## 7. Adopting an existing Laravel monolith

```
🧑 /monch-arch:init we have a 6-year-old Laravel app, help us get it under control

🤖 Detected: php/laravel. 182k lines, 61 contributors over the years, 9 active in 90 days.
   Growth advisor on the current code:
     [high]   No recorded architecture, so boundaries are implicit
     [high]   Messages published without an outbox (dispatch() inside DB::transaction in 23 files)
     [medium] 14 files over 1000 lines (app/Services/OrderService.php: 3,412 lines)
   Proposed contexts from the folder and table structure: catalog, ordering, billing, shipping, customers, reporting.
   Biggest tangle: ordering and billing write the same `orders` table.

   Recommendation: Stack B in place, moving to app/Modules/<Context> step by step (Strangler inside the monolith).
   Eloquent stays as Active Record for catalog and reporting (CRUD); ordering and billing get a domain model
   behind repositories (ADR-0002). First steps: Deptrac baseline (record existing violations, block new ones),
   outbox for the 23 dispatch sites, then extract ordering's write path.

🧑 Sounds right. Start with Deptrac and the outbox.

🤖 deptrac.yaml generated with a baseline of 311 existing violations (new ones fail CI).
   Outbox: outbox_messages migration, OutboxRecorder, scheduled RelayOutbox command, and
   ShouldDispatchAfterCommit for in-process listeners. Tests cover rollback and duplicate delivery.
```

## 8. Growth: monolith to selected services

```
🧑 /monch-arch:evolve

🤖 Where you are: modular monolith (Stack B), 6 contexts, 140k lines, 17 contributors, 1 deployable.
   Changed since baseline (2026-03-02): lines ×2.4, contributors 6 → 17.
   Doubts: ADR-0001 assumed deploy_independence = false; payments now ships on a separate PCI release process.

   Now
     1. [high] Cycle ordering <-> pricing (34 imports). Pricing reads Order internals for promotions.
        → publish OrderPriced/PromotionApplied events; pricing keeps its own read model. (/monch-arch:feature)
   Next
     2. [medium] 'payments' is an extraction candidate: 212 commits in 90 days, 6% co-change, PCI cadence.
        → Strangler: carve-out behind PaymentsApi, database per service, outbox + Pact contracts. (/monch-arch:revisit ADR-0001)
   Watch
     3. ordering is 41% of the code. Split candidates once returns/claims arrive.
   Not recommended now
     • extracting catalog or reporting: they change together with ordering (co-change 52%).

🧑 Let's do 1 and 2.

🤖 /monch-arch:revisit ADR-0001 → ADR-0012 "Extract payments as a service (PCI scope)"
   Plan: 1) PaymentsApi facade + contract tests  2) outbox events  3) separate schema  4) new ECS service
   behind the gateway with a feature flag  5) cut over  6) remove the old code path.
```

## 9. Serverless sprawl on GCP

```
🤖 Growth advisor (session start):
   - [high] Functions call other functions synchronously (src/notify/index.ts calls https://pricing-…run.app directly)
   - [medium] Function sprawl: 73 functions across 2 contexts

🧑 /monch-arch:evolve

🤖 Stack S on GCP (Cloud Run functions + Pub/Sub). 73 functions, 2 recorded contexts, 4 actually visible in code.
   Doubt: ADR-0003 assumed load_profile = spiky; Cloud Monitoring exports in docs/ops show steady 400 req/s on checkout.
   Roadmap:
     1. Group functions by bounded context: 4 Terraform modules, one service account each
     2. Replace sync function→function calls with Pub/Sub events + a Workflows saga for checkout
     3. Move checkout's hot path to a Cloud Run service with min instances (steady load, p95 target)
   Not now: GKE. Cloud Run covers the steady path without cluster ops.
```

## 10. Production readiness (Symfony on Kubernetes)

```
🧑 /monch-arch:ready

🤖 Go / no-go: NO-GO, 3 blockers
   Blockers
     - No timeouts on 4 HttpClient services (PaymentGateway, ErpClient, …)
     - Readiness probe checks Redis (non-critical), so one Redis blip removes every pod
     - Threat model: the admin API is reachable without MFA
   Should fix
     - Messenger failure transport has no alert or replay runbook
     - No SLO on checkout latency (driver: p95 < 300 ms)
   Evidence for passing items: secrets via Vault (config/packages/vault.yaml), OTel traces (otel.yaml), …
   Written to docs/readiness/2026-12-14.md. Fix the blockers now?
```

## 11. Pushing back on premature microservices

```
🧑 Management wants microservices. Split everything.

🤖 I can plan that, but first I have a doubt about the premise. ADR-0001 chose a modular monolith for 2 teams and
   no independent deploy needs, and both are still true (5 active contributors, one release cadence).
   The advisor would flag "more services than the team can own" right away. Splitting 6 contexts means
   6 pipelines, a broker, sagas, tracing and contract tests for 5 people.
   Options: (a) extract only the context with a real need (none today), (b) a full split, with the costs above,
            (c) keep the monolith and write ADR-0009 explaining the thresholds that would trigger a split.
   I'd go with (c). I can draft the note for management.
```

## 12. Explaining a pattern in your code

```
🧑 /monch-arch:explain outbox

🤖 In this repo: PlaceOrder (src/wholesale/ordering/application/place_order.py:31) writes OrderPlaced to
   the `outbox` table in the same SQLAlchemy session as the order. relay.py publishes it to EventBridge
   every 2 s and marks published_at.
   Why: if the process dies after commit, the event is still sent; if the transaction rolls back, nothing is sent.
   Cost: at-least-once delivery, so invoicing's consumer deduplicates by message_id; about 2 s added latency.
   On AWS you could replace polling with DynamoDB Streams + EventBridge Pipes if you move orders to DynamoDB.
   Don't use it for: in-process reactions inside one module (call the handler directly after commit).
```
