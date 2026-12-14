# Microservices and serverless (AWS, GCP)

## Microservices checklist
1. Service boundary = bounded context, owned by one team.
2. Own data store; no shared schema.
3. Outbox for events, idempotent consumers, DLQ with replay.
4. Sagas for cross-service writes (Step Functions, Workflows, or an orchestrator service).
5. An API gateway at the edge; service discovery inside (Kubernetes DNS, ECS Service Connect, Cloud Run URLs).
6. Timeouts, retries, circuit breakers on every remote call; bulkheads per dependency.
7. OpenTelemetry tracing and correlation across HTTP and messages; RED metrics; SLOs per service.
8. Contract tests (Pact) and schema registry checks in CI; versioned APIs and events.
9. Its own CI/CD pipeline, IaC and canary releases; a least-privilege identity.
10. Health probes; graceful shutdown; config from the environment and secrets manager.

Anti-patterns:
- **Distributed monolith:** services that must deploy together, or share a database.
- **Chatty synchronous chains** of more than 3 hops.
- **Nano-services:** more services than developers.
- **Shared libraries containing domain logic.**

Platform choice:

| Need | AWS | GCP |
|---|---|---|
| Simplest containers | App Runner / ECS Fargate | Cloud Run |
| Full orchestration | EKS | GKE Autopilot |
| Events | EventBridge, SNS + SQS | Pub/Sub, Eventarc |
| Workflows / sagas | Step Functions | Workflows |
| Tracing | X-Ray / ADOT | Cloud Trace (OTel) |

## Serverless design
- **Function per use case** (or per event type). The handler is an inbound adapter:
  1. parse and validate the event
  2. call the application use case
  3. map the result or errors
  
  Domain and application code is shared within the context's deployable (layer or package), never through calls to other functions.
- **Group by bounded context.** One stack (SAM, CDK or Terraform module, Serverless service) per context, with its own data, IAM and alarms.
- **Async first.**
  - Storage-first APIs: API Gateway → SQS or EventBridge, and Cloud Tasks or Pub/Sub on GCP.
  - Events between contexts; workflows for multi-step processes.
  - **No synchronous Lambda-to-Lambda invokes.**
- **Idempotency everywhere:** triggers retry (SQS, EventBridge, Pub/Sub, Eventarc). Use Powertools Idempotency on AWS, or a processed-message table / Firestore TTL documents on GCP.
- **Failure handling:** DLQs or on-failure destinations; partial batch responses for SQS; Pub/Sub dead-letter topics; alarms on DLQ depth.
- **Limits:** concurrency limits (reserved concurrency, Cloud Run max instances) protect databases. Use RDS Proxy or connection pooling (Cloud SQL connector), or prefer DynamoDB or Firestore for very high fan-out.
- **Latency:** cold-start mitigation for synchronous endpoints with latency targets:
  - AWS: provisioned concurrency, SnapStart, small bundles, ARM64
  - GCP: Cloud Run min instances, startup CPU boost
- **Observability:** structured logs with correlation ids; tracing (X-Ray, ADOT, Cloud Trace); metrics (Powertools Metrics / EMF, Cloud Monitoring); dashboards per context.
- **Security:** least-privilege role or service account per function; secrets from Secrets Manager or Secret Manager; no long-lived keys.
- **Cost:** watch high-throughput steady workloads. Above a sustained load, containers (Fargate, Cloud Run with always-on CPU) can be cheaper. Record the `load_profile` driver and revisit it.

## When serverless stops fitting (doubt triggers)
- sustained high, steady load (cost)
- strict p99 latency that cold starts violate
- long-running or stateful processing beyond function limits
- heavy fan-out to relational databases
- local development and testing friction slowing the team

Common evolutions: move hot paths to Cloud Run, Fargate or ECS, and keep event glue serverless.
