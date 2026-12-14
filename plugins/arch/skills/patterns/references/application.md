# Application patterns (PoEAA)

## Service layer / use cases
- One application service method, or one use-case class, per business operation: `PlaceOrder`, `CancelOrder`.
- Responsibilities: load aggregates through repositories, call domain behaviour, save, publish events (to the outbox), handle the transaction, and check authorization at the operation level.
- Input and output are DTOs or commands. Never leak ORM entities to controllers.
- Keep it thin. If a service method contains `if` statements about business rules, move them into the domain.

## Transaction script
Fine for simple contexts (admin, reporting, CRUD). Record the choice in an ADR. Move to a domain model when rules multiply or are duplicated across scripts.

## Repository, data mapper and unit of work
- Repository interfaces live in the domain or application layer. Implementations live in adapters.
- Data mapper: the ORM maps rows to domain objects (JPA, Doctrine, SQLAlchemy imperative mapping, TypeORM entities kept in infrastructure plus a mapper).
- Unit of work: the ORM session (EntityManager, Doctrine EntityManager, SQLAlchemy Session, EF DbContext, Prisma `$transaction`). One per use case. The outbox insert joins the same unit of work.

## Active Record
ORM objects with persistence methods (Eloquent, Django models, Rails, TypeORM with BaseEntity). Good for CRUD. In rich domains, keep them as persistence models in infrastructure and map them to domain objects. The plugin flags Active Record imports in `domain/`.

## Mediator / command bus
Commands, queries and events go through a bus to handlers. Middleware handles logging, validation, transactions and authorization. Implementations: NestJS CQRS, Symfony Messenger, MediatR/Wolverine, or a small hand-written bus in Python. Don't route everything through the bus in tiny apps.

## Module facade
Each module exports one entry point, for example `ordering/index.ts`, `ordering/public/__init__.py`, `App\Ordering\Contracts\OrderingApi`, or `ordering.api.OrderingFacade`. Other modules depend only on it. Facades return DTOs, not entities.

## Optimistic locking
Add a version column to aggregate tables. Update with `WHERE id = ? AND version = ?`, and treat zero affected rows as a conflict (409 / retry the command).
