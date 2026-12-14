# API and edge

## API gateway
Routing, authentication (JWT validation), rate limits, request size limits, TLS and CORS at the edge. Keep business logic out of the gateway. Options include Kong, NGINX, Envoy, AWS API Gateway, GCP API Gateway or Apigee, and Azure APIM.

## Backend for Frontend (BFF)
One backend per client type that composes and shapes data for that client. In Next.js, route handlers and server actions are the BFF. They call application services and contain no business rules.

## Strangler Fig
1. Put a routing layer (gateway or proxy) in front of the legacy system.
2. Build one capability in the new system behind an ACL.
3. Route that capability's traffic to the new system, with a feature flag for rollback.
4. Sync data with CDC or events while both systems run.
5. Remove the legacy code path.

Repeat per capability. Pin legacy behaviour with contract tests before moving each route.

## API design rules
- Resource-oriented REST, or gRPC internally, or GraphQL for client-driven composition.
- Errors as RFC 9457 problem+json.
- **Idempotency keys** on POSTs with side effects: store key → response for 24h; repeated requests return the stored response; the same key with a different payload returns 422.
- **Pagination** with cursors for large or changing collections.
- **Versioning**:
  - only additive changes within a version
  - a new major version (URL or header) for breaking changes
  - a deprecation header and a sunset date
  - the same discipline for events
- OpenAPI or AsyncAPI specs in the repository, generated or verified in CI.

## Service discovery and mesh
Use platform DNS (Kubernetes services, Cloud Run URLs, ECS Service Connect / Cloud Map). Introduce a mesh (Istio, Linkerd, App Mesh, Cloud Service Mesh) only when uniform mTLS, retries and telemetry across many services justify its operational cost.
