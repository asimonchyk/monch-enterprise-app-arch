# Go recipes

- Layout: `internal/<context>/{domain,app,adapters}`, with `cmd/<service>/main.go` as the composition root. `internal/` prevents imports from outside the module.
- Outbox: an outbox table in the same `sql.Tx`, plus a relay goroutine/worker (`SELECT ... FOR UPDATE SKIP LOCKED`).
- Resilience: `context.WithTimeout` everywhere, `sony/gobreaker`, `cenkalti/backoff`.
- Architecture tests: go-arch-lint or depguard rules (domain must not import `net/http`, `database/sql` or drivers).
- Observability: OpenTelemetry Go. Testing: testcontainers-go.
