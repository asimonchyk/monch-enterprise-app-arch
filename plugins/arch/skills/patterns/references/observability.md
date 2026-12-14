# Observability

- **Structured logs:** JSON with `timestamp`, `level`, `service`, `version`, `trace_id`, `span_id`, `correlation_id`, `tenant_id` and `user_id` (if allowed), plus `event`. Log business events and errors, not every function call. Never log secrets or PII.
- **Correlation:** accept or generate `traceparent` (W3C Trace Context) at the edge; propagate it through HTTP clients and message headers; put it in every log line.
- **Tracing:** OpenTelemetry SDK with auto-instrumentation, exporting to Jaeger, Tempo, Honeycomb, AWS X-Ray or GCP Cloud Trace. Propagate context across async boundaries (outbox headers, queue attributes).
- **Metrics:**
  - RED per endpoint and consumer: rate, errors, duration histograms.
  - USE per resource: utilisation, saturation, errors.
  - Business KPIs: orders/min, payment failures.
  - Queue lag and DLQ depth.
- **SLOs:** 2–4 user-facing SLIs per service (availability, latency p95/p99, freshness for async flows). Alert on error-budget burn rate, not on raw thresholds.
- **Dashboards per context:** golden signals, dependencies, queue lag, recent deploys.
- **Runbooks:** one per alert (symptom, checks, mitigation, escalation).
