# PHP recipes (Laravel, Symfony)

## Layout (PSR-4: `"App\\": "src/"`)
```
src/Ordering/
  Contracts/          # public API: OrderingApi interface, DTOs, integration events
  Domain/             # entities, value objects, events, repository interfaces. No Illuminate/Doctrine/HTTP
  Application/        # command and query handlers (use cases)
  Infrastructure/     # Eloquent models / Doctrine mappings, repositories, publishers, clients
  UI/Http/            # controllers, requests, resources (inbound adapters)
```
- **Laravel:** register each context's bindings in its own `OrderingServiceProvider`. Keep `app/` for framework glue, or use `app/Modules/<Context>` with its own PSR-4 root.
- **Symfony:** the default `src/` with these folders. Map Doctrine with XML or PHP mapping files in `Infrastructure/Persistence`, so domain classes stay free of attributes.

## Aggregate
```php
final class Order
{
    /** @var list<object> */
    private array $events = [];
    private function __construct(private OrderId $id, private array $lines, private OrderStatus $status) {}

    public static function create(OrderId $id): self { return new self($id, [], OrderStatus::Draft); }

    public function place(): void
    {
        if ($this->lines === []) { throw new DomainException('Cannot place an empty order'); }
        if ($this->status !== OrderStatus::Draft) { throw new DomainException('Already placed'); }
        $this->status = OrderStatus::Placed;
        $this->events[] = new OrderPlaced($this->id, $this->total());
    }

    /** @return list<object> */
    public function pullEvents(): array { $e = $this->events; $this->events = []; return $e; }
}
```

## Outbox
- **Laravel:**
```php
DB::transaction(function () use ($order) {
    $this->orders->save($order);                        // Eloquent model mapped from the aggregate
    foreach ($order->pullEvents() as $event) {
        OutboxMessage::create([
            'id' => (string) Str::uuid(), 'type' => $event::class,
            'payload' => json_encode($this->serializer->toArray($event)),
            'headers' => json_encode(['correlation_id' => Context::get('correlation_id')]),
        ]);
    }
});
// app/Console/Commands/RelayOutbox.php, scheduled every minute (or a long-running worker):
// select unpublished rows with lockForUpdate()->skipLocked(), publish, mark published_at.
```
  Laravel events and queued listeners dispatched inside a transaction are **not** transactional. Use `ShouldDispatchAfterCommit` for in-process listeners and the outbox for integration events.
- **Symfony:** Messenger with the Doctrine transport and the `doctrine_transaction` middleware stores messages in the same transaction (an outbox), and a worker (`messenger:consume`) relays them to AMQP, SQS or Pub/Sub.
```yaml
framework:
  messenger:
    buses:
      command.bus: { middleware: [doctrine_transaction] }
    transports:
      outbox: 'doctrine://default?queue_name=outbox'
      broker: '%env(MESSENGER_TRANSPORT_DSN)%'
    routing:
      'App\Ordering\Contracts\Event\*': outbox
```
- **Idempotent consumer:** a `processed_messages` table with a unique `message_id`, checked in a middleware or at the start of the job.

## Tenant context
A request-scoped `TenantContext` service set by middleware (Laravel) or an event subscriber (Symfony) from the token. Add global scopes (Eloquent) or Doctrine filters, plus Postgres RLS. Pass the tenant id in queued job payloads and message headers. Options: `stancl/tenancy` or `spatie/laravel-multitenancy` (Laravel).

## Resilience
Guzzle `timeout` and `connect_timeout`, Guzzle retry middleware with backoff, and `ackintosh/ganesha` circuit breaker. On Symfony, use the HttpClient `RetryableHttpClient` and Messenger retry strategies.

## Architecture tests: Deptrac (`deptrac.yaml`)
```yaml
deptrac:
  paths: ["./src"]
  layers:
    - { name: Domain,         collectors: [{ type: directory, value: 'src/.*/Domain/.*' }] }
    - { name: Application,    collectors: [{ type: directory, value: 'src/.*/Application/.*' }] }
    - { name: Infrastructure, collectors: [{ type: directory, value: 'src/.*/Infrastructure/.*' }] }
    - { name: UI,             collectors: [{ type: directory, value: 'src/.*/UI/.*' }] }
    - { name: Framework,      collectors: [{ type: classNameRegex, value: '#^(Illuminate|Symfony\\Component\\HttpFoundation|Doctrine\\ORM)\\\\#' }] }
  ruleset:
    Domain: ~
    Application: [Domain]
    Infrastructure: [Domain, Application, Framework]
    UI: [Application, Domain, Framework]
```
Add one Deptrac config (or ruleset) per context boundary, for example "Ordering may use Billing\Contracts only". With Pest, `arch()->expect('App\Ordering\Domain')->not->toUse(['Illuminate', 'Doctrine'])`.

## Libraries
- Laravel: Pennant (flags), Horizon (queues), spatie/laravel-permission (RBAC), spatie/laravel-health
- Symfony: Messenger, Security, RateLimiter
- Doctrine Migrations / Laravel migrations
- OpenTelemetry auto-instrumentation for Laravel and Symfony
- PHPUnit/Pest, Testcontainers for PHP or docker-compose services in CI
