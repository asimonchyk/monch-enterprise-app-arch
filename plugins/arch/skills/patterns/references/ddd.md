# Domain-Driven Design

## Strategic design
- **Bounded context**: a boundary in which one model and one language apply. Find contexts with event storming: list domain events on a timeline, group them by the actors and policies that own them, and draw boundaries where the language changes ("Order" in Sales is not "Order" in Shipping). Aim for 2–7 contexts in a new system.
- **Context map**: write down each relationship.
  - *Customer/Supplier*: downstream needs drive the upstream API.
  - *Conformist*: downstream accepts the upstream model as is.
  - *Anti-Corruption Layer*: downstream translates the upstream model.
  - *Open Host Service + Published Language*: upstream offers a stable, documented API or event schema.
  - *Shared Kernel*: a tiny, jointly owned model. Use it sparingly.
- **Subdomains**: core (invest: rich model, best people), supporting (simpler), generic (buy or reuse: auth, billing provider, email).

## Tactical design
- **Entity**: has an identity and a lifecycle. Equality by id.
- **Value object**: immutable, validated on creation, equality by value (Money, EmailAddress, DateRange, Quantity). Prefer value objects over primitives.
- **Aggregate**: a consistency boundary.
  - Rules: modify one aggregate per transaction; reference other aggregates by id; keep aggregates small; enforce invariants in methods (`order.addLine()`, not `order.lines.push()`).
  - Use optimistic locking (a version column).
- **Domain event**: a past-tense fact raised by the aggregate (`OrderPlaced`). It carries ids and the data consumers need. Collect events on the aggregate and dispatch them after the transaction commits (in-process), or store them in the outbox (integration).
- **Repository**: one per aggregate root. Load by id, save the whole aggregate. Queries for screens go to read models, not repositories.
- **Domain service**: logic that spans aggregates or needs a policy (pricing, allocation). Stateless.
- **Factory**: complex creation rules.
- **Specification**: reusable business predicates.

## Anti-corruption layer
An adapter plus a translator between external DTOs and your model. Keep the external vocabulary in the ACL package only. Test it with recorded payloads and contract tests.

## Smells
- Entities with only getters and setters, and all logic in services (an anemic model). Fine for CRUD contexts, not for the core domain.
- An aggregate that loads thousands of children: split it, or use a read model.
- One "common" or "shared" module that everyone imports: it is a hidden context or a shared kernel. Name it and own it.
- The same table written by two modules: the boundary is wrong.

## Verification
- Domain tests run without a framework or database.
- Each aggregate exposes behaviour; there are no public setters on invariant-carrying state.
- Contexts reference each other only through ids, facades or events (the plugin checks this).
