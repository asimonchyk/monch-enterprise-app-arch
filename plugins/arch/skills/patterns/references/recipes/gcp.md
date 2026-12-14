# GCP recipes (serverless and microservices)

## Cloud Run service per context (Terraform)
```hcl
resource "google_service_account" "ordering" { account_id = "ordering-svc" }

resource "google_cloud_run_v2_service" "ordering" {
  name     = "ordering"
  location = var.region
  template {
    service_account = google_service_account.ordering.email          # least privilege
    scaling {                                                          # cold starts / bulkhead
      min_instance_count = 1
      max_instance_count = 20
    }
    max_instance_request_concurrency = 40
    containers {
      image = var.image
      env {
        name  = "PUBSUB_TOPIC"
        value = google_pubsub_topic.ordering_events.name
      }
      env {
        name = "DB_PASSWORD"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.db.secret_id
            version = "latest"
          }
        }
      }
      startup_probe {
        http_get { path = "/health/ready" }
      }
      liveness_probe {
        http_get { path = "/health/live" }
      }
    }
  }
}

resource "google_pubsub_topic" "ordering_events" { name = "ordering-events" }
resource "google_pubsub_topic" "ordering_dlq"    { name = "ordering-events-dlq" }

resource "google_pubsub_subscription" "billing_on_ordering" {
  name  = "billing-on-ordering"
  topic = google_pubsub_topic.ordering_events.id
  enable_exactly_once_delivery = true
  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }
  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.ordering_dlq.id
    max_delivery_attempts = 5
  }
  push_config {
    push_endpoint = "${google_cloud_run_v2_service.billing.uri}/events"
    oidc_token { service_account_email = google_service_account.pubsub_invoker.email }
  }
}
```
- **Outbox:** an outbox table in Cloud SQL/AlloyDB in the same transaction, then a relay (a Cloud Run job on Cloud Scheduler, or Datastream CDC) that publishes to Pub/Sub. With Spanner, use change streams.
- **Idempotent consumer:** Pub/Sub exactly-once (pull) where available, plus a processed-message table (or Firestore documents with a TTL) keyed by `message_id`.
- **Sagas:** Cloud Workflows with `try/retry/except` and compensation steps calling the services.
- **Async request-reply:** Cloud Tasks for targeted, rate-limited dispatch with retries.
- **Functions:** Cloud Run functions (`functions-framework`) triggered by Eventarc. Keep the handler thin; it calls the application use case.
- **Cold starts:** `min_instance_count`, startup CPU boost, small images.
- **Security:** a service account per service, IAM conditions, Secret Manager, Identity Platform or an external IdP, IAP for internal tools.
- **Observability:** OpenTelemetry → Cloud Trace and Cloud Monitoring; structured JSON logs with the `logging.googleapis.com/trace` field; SLOs with burn-rate alerts.
- **Delivery:** Cloud Build or GitHub Actions with Workload Identity Federation; Cloud Deploy canary or Cloud Run traffic splitting with revision tags.

## Microservices on GKE
- GKE Autopilot with one namespace per context, Workload Identity, Cloud Service Mesh if mTLS and uniform policies are needed, and Gateway API at the edge.
- Testing: the Pub/Sub, Firestore and Spanner emulators in Testcontainers.
