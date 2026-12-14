# Java / Kotlin recipes (Spring Boot)

- Layout: `com.acme.<context>.{domain,application,adapters}`. Use Spring Modulith to verify modules and its event publication registry as an outbox.
- Outbox: Spring Modulith `@ApplicationModuleListener` + `spring-modulith-events-jpa`, or an outbox table + Debezium.
- Resilience: Resilience4j (`@CircuitBreaker`, `@Retry`, `@TimeLimiter`, `@Bulkhead`).
- Architecture tests: ArchUnit `layeredArchitecture()`, `noClasses().that().resideInAPackage("..domain..").should().dependOnClassesThat().resideInAnyPackage("org.springframework..", "jakarta.persistence..")`.
- Observability: Micrometer + OpenTelemetry. Testing: JUnit 5 + Testcontainers + Pact JVM.
