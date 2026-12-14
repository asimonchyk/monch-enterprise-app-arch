# Enterprise integration patterns

## Message design
- An envelope with `message_id`, `type`, `schema_version`, `occurred_at`, `correlation_id`, `causation_id`, `tenant_id` (if multi-tenant), `producer`, and a payload.
- Events are past-tense facts (`InvoiceIssued`). Commands are imperatives with exactly one receiver (`IssueInvoice`).
- Schemas live in a registry or a contracts package (JSON Schema, Avro, Protobuf, EventBridge Schema Registry, Pub/Sub schemas). Only make backward-compatible changes; a breaking change needs a new version or a new type.

## Channels
- **Publish-subscribe:** Kafka topics, SNS/EventBridge, GCP Pub/Sub, RabbitMQ fanout.
- **Point-to-point and competing consumers:** SQS, Cloud Tasks, RabbitMQ queues, Kafka consumer groups.
- **Ordering:** only per key (Kafka partition key, SQS FIFO message group, Pub/Sub ordering key). Design consumers to tolerate out-of-order delivery across keys.

## Routing and transformation
- Content-based router: EventBridge rules, Eventarc filters, RabbitMQ topic exchanges.
- Message translator / ACL: translate external formats at the boundary.
- Splitter / aggregator / scatter-gather: correlate by `correlation_id`; set completion conditions and timeouts.
- Claim check: put large payloads in object storage (S3, GCS) and send the key.

## Failure handling
- Retry with backoff for transient errors, then send to a **dead-letter channel** after N attempts (SQS DLQ, Pub/Sub dead-letter topic, Kafka DLT).
- DLQs need alerting, an inspection tool and a replay procedure (runbook).
- Poison messages must not block a partition. Park them and continue.

## Process manager vs saga
A process manager keeps state and decides the next step dynamically (for example, a branching onboarding flow). On AWS and GCP, prefer managed workflows (Step Functions, Workflows) over hand-rolled state machines.

## Async request-reply
Return `202 Accepted` with a `Location: /operations/{id}` status resource, or call back with a webhook. Always use idempotency keys on the initial request.
