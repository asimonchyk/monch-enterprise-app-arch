# Data and consistency

## Transactional outbox
**Problem:** "save, then publish" loses events when the process crashes in between, and "publish, then save" sends events for rolled-back changes.

**Solution:**
1. In the same DB transaction as the aggregate change, insert a row into `outbox`. Columns: `id (uuid)`, `aggregate_type`, `aggregate_id`, `type`, `payload (json)`, `headers (json: correlation_id, tenant_id, schema_version)`, `occurred_at`, `published_at NULL`.
2. A relay publishes unpublished rows in order and marks them published. Options:
   - polling (`SELECT … FOR UPDATE SKIP LOCKED LIMIT 100`)
   - CDC (Debezium, DynamoDB Streams + EventBridge Pipes, Datastream)
   - framework support (Symfony Messenger Doctrine transport, MassTransit, Spring Modulith)
3. Delivery is at-least-once, so consumers must be idempotent.
4. Clean up published rows after N days.

**Verify:**
- a test that rolls back the transaction and asserts no outbox row
- a test that kills the relay mid-batch and asserts no loss

## Idempotent consumer (inbox)
1. Each message has a unique `message_id`.
2. In the handler's transaction, insert into `processed_messages(message_id, consumer)` with a unique constraint. On a duplicate key, skip.
3. Side effects outside the DB (email, payment calls) use idempotency keys on the provider.

**Verify:** process the same message twice and assert a single effect.

## Saga
A business transaction across contexts or services as a sequence of local transactions, each with a compensation.
- **Orchestration:** one coordinator (a saga class, AWS Step Functions, GCP Workflows) sends commands and reacts to replies. Easier to see and monitor. Best for 3 or more steps.
- **Choreography:** each service reacts to events. Simple for 2–3 steps. Becomes hard to follow beyond that.
- Design rules:
  - Order the steps so the *pivot* (the step after which no compensation is possible, such as capturing a payment) comes last.
  - Compensations are business operations (`ReleaseStock`), not DB rollbacks.
  - Persist saga state; handle timeouts; make every step idempotent.

**Verify:** a failure at each step leads to compensation; duplicate messages are harmless; the timeout path is covered.

## CQRS
Separate write models (aggregates) from read models (query-shaped tables or views). Start with the same database (views or projection tables). Move to a separate store only for scale or search. Read models are eventually consistent: tell the UI, or read your own writes from the write model.

## Event sourcing
Store events as the source of truth and rebuild state by replay. It needs:
- an event store with optimistic concurrency per stream
- upcasting for event schema changes
- snapshots for long streams
- projections for queries
- a GDPR strategy (crypto-shredding or separate PII storage)

Use it only for contexts where history is the business requirement (ledgers, compliance).

## CDC
Stream DB changes (Debezium, DynamoDB Streams, Spanner change streams, Datastream) to build read models, relay the outbox, or sync legacy systems during a Strangler migration. Don't expose raw table changes as public events; translate them to domain events.

## Database per service / schema per module
Each module or service owns its tables. Other parts use its API or events, or keep local read models. Shared reference data is replicated through events.

## Distributed transactions (2PC/XA)
Avoid them in modern systems. They are unsupported by most brokers and cloud databases, and they couple availability. Use outbox + saga instead.
