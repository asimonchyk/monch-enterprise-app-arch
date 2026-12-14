# Testing strategy

- **Unit tests** for the domain, with no framework or DB. They should be fast and the most numerous.
- **Application tests:** use cases with in-memory fakes for ports.
- **Integration tests** for adapters against real infrastructure with Testcontainers (Postgres, Kafka, Redis, LocalStack for AWS, GCP emulators for Pub/Sub, Firestore and Spanner). Cover the outbox, idempotency and repositories.
- **Contract tests** between deployables: Pact (HTTP and messages) or schema compatibility checks in the registry.
- **Architecture tests** that mirror `.arch/arch.json`:

| Language | Tool | Rules to express |
|---|---|---|
| Python | import-linter (`.importlinter` with `layers` and `independence` contracts) | domain imports no framework; contexts are independent except via public packages |
| TypeScript | dependency-cruiser (`forbidden` rules) or eslint-plugin-boundaries | the same, as forbidden paths |
| PHP | Deptrac (layers + rulesets), PHPat, or Pest `arch()` | the same, as layers and rulesets |
| Java/Kotlin | ArchUnit, Spring Modulith, Konsist | the same |
| .NET | NetArchTest, ArchUnitNET | the same |
| Go | go-arch-lint, depguard | the same |

- **End-to-end:** a few critical journeys only.
- **Resilience tests:** fault injection with Toxiproxy, chaos experiments in staging.
- **Load tests** (k6, Gatling, Locust) against the recorded `peak_rps` driver plus headroom.
