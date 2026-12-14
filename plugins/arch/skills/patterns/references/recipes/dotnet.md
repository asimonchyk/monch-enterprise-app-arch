# .NET recipes (ASP.NET Core)

- Layout: per context, `Ordering.Domain`, `Ordering.Application`, `Ordering.Infrastructure`, `Ordering.Api` projects. Project references enforce the direction.
- Mediator: MediatR or Wolverine. Outbox: MassTransit EF Core outbox, or Wolverine durable messaging.
- Resilience: `Microsoft.Extensions.Http.Resilience` (Polly v8 pipelines).
- Architecture tests: NetArchTest, e.g. `Types.InAssembly(domain).ShouldNot().HaveDependencyOnAny("Microsoft.EntityFrameworkCore", "Microsoft.AspNetCore")`.
- Observability: OpenTelemetry .NET. Testing: xUnit + Testcontainers + PactNet.
