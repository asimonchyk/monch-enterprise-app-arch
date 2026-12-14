# TypeScript recipes (NestJS, Express/Fastify, Next.js)

## Layout
```
src/modules/ordering/
  index.ts                 # public API: export facade + event types only
  domain/                  # classes, value objects, events. No @nestjs, ORM or HTTP imports
  application/             # use cases, ports (interfaces)
  infrastructure/          # TypeORM/Prisma repositories, publishers, HTTP clients
  api/                     # controllers / route handlers (inbound adapters)
  ordering.module.ts       # NestJS module (composition), exports the facade provider
```
In `tsconfig.json`, set `"paths": {"@modules/*": ["src/modules/*"]}`. Other modules import from `@modules/ordering` (the index), never from `@modules/ordering/domain/...`. The plugin checks this.

## Aggregate
```ts
export class Order {
  private events: DomainEvent[] = [];
  private constructor(readonly id: OrderId, private lines: OrderLine[], private status: 'draft' | 'placed', readonly version: number) {}
  static create(id: OrderId) { return new Order(id, [], 'draft', 0); }
  place(): void {
    if (this.lines.length === 0) throw new DomainError('empty order');
    if (this.status !== 'draft') throw new DomainError('already placed');
    this.status = 'placed';
    this.events.push(new OrderPlaced(this.id, this.total()));
  }
  pullEvents(): DomainEvent[] { const e = this.events; this.events = []; return e; }
}
```

## Use case with outbox (Prisma)
```ts
export class PlaceOrder {
  constructor(private readonly prisma: PrismaClient, private readonly orders: OrderRepositoryFactory) {}
  async execute(cmd: { orderId: string }) {
    await this.prisma.$transaction(async (tx) => {
      const repo = this.orders.with(tx);
      const order = await repo.get(cmd.orderId);
      order.place();
      await repo.save(order);                                    // optimistic lock on version
      await tx.outbox.createMany({ data: order.pullEvents().map(toOutboxRow) });
    });
  }
}
```
- Relay: a `@nestjs/schedule` cron, or a BullMQ repeatable job, that selects unpublished rows `FOR UPDATE SKIP LOCKED` (raw SQL), publishes them (kafkajs/amqplib/SNS/Pub/Sub) and marks them published.
- NestJS CQRS `EventBus` is in-process only. Use it for intra-module reactions; use the outbox for integration events.
- Idempotent consumer: a `processed_messages` table with a unique `message_id`, inside the handler transaction.

## Tenant context
`nestjs-cls` (or `AsyncLocalStorage`) holds the tenant id, set by a guard or middleware from the JWT. Repositories add `where: { tenantId }`; Postgres RLS uses `SET LOCAL app.tenant_id` in each transaction.

## Resilience
`cockatiel`: `wrap(retry(handleAll, { maxAttempts: 3, backoff: new ExponentialBackoff() }), circuitBreaker(handleAll, { halfOpenAfter: 10_000, breaker: new ConsecutiveBreaker(5) }), timeout(2000))`. With axios, set a `timeout`.

## Architecture tests: dependency-cruiser (`.dependency-cruiser.cjs`)
```js
module.exports = {
  forbidden: [
    { name: 'domain-is-pure', severity: 'error',
      from: { path: '^src/modules/[^/]+/domain' },
      to: { path: 'node_modules/(@nestjs|typeorm|@prisma|express|fastify|axios|kafkajs)' } },
    { name: 'domain-inward-only', severity: 'error',
      from: { path: '^src/modules/([^/]+)/domain' },
      to: { path: '^src/modules/$1/(application|infrastructure|api)' } },
    { name: 'application-not-infrastructure', severity: 'error',
      from: { path: '^src/modules/([^/]+)/application' },
      to: { path: '^src/modules/$1/(infrastructure|api)' } },
    { name: 'modules-via-public-api', severity: 'error',
      from: { path: '^src/modules/([^/]+)/' },
      to: { path: '^src/modules/([^/]+)/.+', pathNot: ['^src/modules/$1/', '^src/modules/[^/]+/index\\.ts$'] } },
  ],
  options: { tsConfig: { fileName: 'tsconfig.json' } },
};
```
Run `npx depcruise src --config .dependency-cruiser.cjs` in CI. An alternative is `eslint-plugin-boundaries`.

## Next.js
- `app/` route handlers and server actions are adapters (a BFF) that call `src/modules/*/application`.
- No business rules in components.
- Auth.js for OIDC.
- Server-only code is marked with `import 'server-only'`.

## Libraries
NestJS (+ @nestjs/cqrs, @nestjs/terminus), Prisma/TypeORM/Drizzle, pino/nestjs-pino, @opentelemetry/sdk-node, cockatiel/opossum, zod for validation at the edge, testcontainers (node), vitest/jest, Pact JS.
