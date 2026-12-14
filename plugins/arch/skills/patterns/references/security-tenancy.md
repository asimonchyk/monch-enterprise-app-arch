# Security and multi-tenancy

## Identity and access
- **Authentication:** OIDC with an identity provider (Keycloak, Auth0, Okta, Entra ID, Cognito, Identity Platform). Short-lived access tokens; validate issuer, audience and expiry; rotate keys through JWKS.
- **Authorization:**
  - RBAC for coarse permissions.
  - ABAC / policy-as-code (OPA, Cedar via Amazon Verified Permissions, Casbin) for rules that depend on attributes (owner, tenant, amount, region).
  - Check authorization in the application layer per use case, not only at the gateway.
- **Service-to-service:** mTLS or signed tokens (client credentials, workload identity: IRSA/EKS Pod Identity, GKE Workload Identity, Cloud Run service accounts).
- **Least privilege:** one identity per service or function, with only the actions it needs.

## Secrets
Secrets live in a vault or cloud secret manager and are injected at runtime. No secrets in the repository, images or logs. Rotate them, and keep secret scanning (gitleaks, trufflehog) in CI.

## Multi-tenancy
| Model | Isolation | Cost | When |
|---|---|---|---|
| Silo: stack, DB or account per tenant | strongest | highest | regulated or enterprise tiers |
| Bridge: schema per tenant | medium | medium | moderate counts, per-tenant customization |
| Pool: shared tables + `tenant_id` | weakest by default; strong with RLS | lowest | many small tenants |

Mixed tiers are common (pool for standard, silo for enterprise).

Rules for the pool model:
1. **Tenant context** is resolved once (from the token claim or domain) and propagated through requests, jobs, messages (header) and logs. Examples: Python contextvars, Node AsyncLocalStorage/nestjs-cls, PHP request-scoped service, Java ScopedValue/ThreadLocal.
2. **Row-level security** in the database (PostgreSQL `ENABLE ROW LEVEL SECURITY` + `SET app.tenant_id`) as a second line of defence behind ORM filters.
3. **Per-tenant limits:** rate limits, quotas, noisy-neighbour protection.
4. Tenant-aware caches, search indices, object-storage prefixes and encryption keys (per-tenant KMS keys for silo tiers).
5. Tests that try cross-tenant access and must fail.

## Audit log
Append-only, written in the same transaction as the change (or from the outbox): who, what, when, tenant, before and after (or a diff), and the correlation id. Keep it separate from application logs; make it tamper-evident (hash chain, WORM storage such as S3 Object Lock).

## Compliance hooks
- GDPR: data inventory per context, erasure and export use cases, retention jobs, consent records, and crypto-shredding for event-sourced data.
- PCI: keep card data out of scope with a tokenizing provider.
- HIPAA: encryption, access audit, a BAA with the cloud provider.
- Data residency: region pinning per tenant.
