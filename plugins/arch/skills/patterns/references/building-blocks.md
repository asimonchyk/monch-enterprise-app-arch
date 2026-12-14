# Building blocks (GoF patterns that recur in enterprise code)

- **Strategy:** pricing or tax rules per country or tenant, payment providers. Select one through a registry or DI.
- **Adapter:** implements a port for an external system (a payment gateway adapter implements `PaymentPort`).
- **Decorator:** cross-cutting behaviour around ports (caching repository, retrying client, metrics) without touching core code.
- **Chain of responsibility / pipeline:** HTTP middleware, bus middleware (validation → auth → transaction → handler).
- **Factory:** aggregate creation with invariants (`Order.place(...)`), or choosing implementations.
- **Observer:** in-process notifications. Across processes, use publish-subscribe with an outbox.

Avoid pattern-for-pattern's-sake: every abstraction needs a second implementation or a test seam to justify it.
