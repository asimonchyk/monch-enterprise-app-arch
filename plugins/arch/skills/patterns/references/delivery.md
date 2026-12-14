# Delivery and operations

- **Twelve-factor:** config in environment variables, stateless processes, logs to stdout, disposability, dev/prod parity.
- **CI:** build → unit tests → architecture tests → integration tests (containers) → contract tests → security scans → artifact. Run `arch.py check --strict` in CI to enforce module rules even for edits made outside Claude.
- **IaC / GitOps:** Terraform/OpenTofu, Pulumi, CDK, SAM, Bicep, or Helm/Kustomize with Argo CD/Flux. One stack per bounded context or service.
- **Migrations:** versioned (Flyway, Liquibase, Alembic, Doctrine/Laravel/TypeORM/Prisma migrations). For zero downtime, use expand/contract: add the new column, write to both, backfill, read the new one, then drop the old one in a later release.
- **Feature flags:** OpenFeature plus a provider (LaunchDarkly, Unleash, Flagsmith, AWS AppConfig, Laravel Pennant). Give every flag an owner and an expiry date; delete it after rollout.
- **Progressive delivery:** canary or blue-green (Argo Rollouts, CodeDeploy for ECS and Lambda aliases, Cloud Run revision traffic split, Cloud Deploy). Roll back automatically on SLO burn.
- **Environments:** ephemeral preview environments per pull request if the cost allows.
