# Python recipes (Django, FastAPI, Flask)

## Layout
```
src/shop/                      # top-level package
  ordering/                    # bounded context
    __init__.py                # public API: re-export the facade and event types only
    public.py                  # OrderingFacade (returns DTOs)
    domain/                    # dataclasses, value objects, aggregates, events. No framework imports.
    application/               # use cases + ports (typing.Protocol)
    adapters/
      api/                     # FastAPI routers / Django views / Flask blueprints
      persistence/             # SQLAlchemy or Django ORM models + repositories
      messaging/               # publishers, consumers
  billing/ ...
  bootstrap.py                 # composition root: wires adapters to ports
```
**Django:** one app per context (`ordering/`), with `domain/` and `application/` packages inside it. `models.py`, `views.py` and `admin.py` are adapters. For a rich context, map models to domain objects in a repository. For a CRUD context, using models directly is acceptable; record it in an ADR.

## Aggregate and value object
```python
from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID, uuid4

@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str
    def __post_init__(self):
        if self.amount < 0: raise ValueError("negative amount")
    def add(self, other: "Money") -> "Money":
        assert self.currency == other.currency
        return Money(self.amount + other.amount, self.currency)

@dataclass(frozen=True)
class OrderPlaced:
    order_id: UUID
    total: Money

@dataclass
class Order:
    id: UUID
    lines: list = field(default_factory=list)
    status: str = "draft"
    version: int = 0
    events: list = field(default_factory=list, repr=False)

    @classmethod
    def create(cls) -> "Order":
        return cls(id=uuid4())

    def place(self) -> None:
        if not self.lines: raise ValueError("cannot place an empty order")
        if self.status != "draft": raise ValueError("already placed")
        self.status = "placed"
        self.events.append(OrderPlaced(self.id, self.total()))
```

## Port and use case
```python
from typing import Protocol

class OrderRepository(Protocol):
    def get(self, order_id: UUID) -> Order: ...
    def save(self, order: Order) -> None: ...

class PlaceOrder:
    def __init__(self, uow: "UnitOfWork"): self.uow = uow
    def __call__(self, order_id: UUID) -> None:
        with self.uow:
            order = self.uow.orders.get(order_id)
            order.place()
            self.uow.orders.save(order)
            self.uow.outbox.add_all(order.events, aggregate="Order", aggregate_id=order.id)
            self.uow.commit()
```

## Transactional outbox (SQLAlchemy)
```python
class SqlAlchemyUnitOfWork:
    def __init__(self, session_factory): self.session_factory = session_factory
    def __enter__(self):
        self.session = self.session_factory()
        self.orders = SqlOrderRepository(self.session)
        self.outbox = OutboxWriter(self.session)       # INSERT INTO outbox in the same session
        return self
    def __exit__(self, *exc):
        self.session.rollback(); self.session.close()
    def commit(self): self.session.commit()

# relay (worker / cron / Celery beat): publish then mark
rows = session.execute(text(
  "SELECT * FROM outbox WHERE published_at IS NULL ORDER BY occurred_at LIMIT 100 FOR UPDATE SKIP LOCKED")).all()
```
- **Django:** write the outbox row inside `transaction.atomic()`. Never publish from `post_save` signals.
- **Idempotent consumer:** `INSERT INTO processed_messages(message_id, consumer)` with a unique constraint; catch `IntegrityError` and skip.

## Tenant context
```python
from contextvars import ContextVar
current_tenant: ContextVar[str] = ContextVar("tenant")
# FastAPI dependency / Django middleware sets it from the token; repositories add the filter;
# Postgres RLS: SET LOCAL app.tenant_id = :tenant at the start of every transaction.
```

## Resilience
`httpx.Client(timeout=httpx.Timeout(2.0, connect=1.0))`, plus `tenacity` (`stop_after_attempt(3)`, `wait_random_exponential`), plus `pybreaker.CircuitBreaker(fail_max=5, reset_timeout=30)`.

## Architecture tests: import-linter (`.importlinter`)
```ini
[importlinter]
root_package = shop

[importlinter:contract:layers]
name = Hexagonal layers per context
type = layers
containers =
    shop.ordering
    shop.billing
layers =
    adapters
    application
    domain

[importlinter:contract:contexts]
name = Contexts are independent (use public API)
type = independence
modules =
    shop.ordering.domain
    shop.billing.domain

[importlinter:contract:pure-domain]
name = Domain has no framework imports
type = forbidden
source_modules =
    shop.ordering.domain
    shop.billing.domain
forbidden_modules =
    fastapi
    django
    sqlalchemy
```
Run `lint-imports` in CI.

## Libraries
FastAPI/Flask/Django; SQLAlchemy 2 + Alembic; structlog; opentelemetry-instrumentation-*; tenacity, pybreaker; testcontainers-python; pytest; mozilla-django-oidc or authlib.
