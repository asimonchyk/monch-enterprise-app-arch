# Resilience

Apply these in order. Each layer assumes the previous ones are in place.
1. **Timeouts** on every remote call: connect and read timeouts that fit the caller's own deadline. Propagate deadlines (gRPC deadline, `X-Request-Deadline`).
2. **Retries** only for transient failures (timeouts, 5xx, 429), with exponential backoff, full jitter, a cap of 3–5 attempts and an overall budget. Only for idempotent operations, or with an idempotency key. Never retry at every layer, because that multiplies the attempts.
3. **Circuit breakers** per dependency: open after a failure-rate threshold, half-open with probes. Expose breaker state as a metric.
4. **Bulkheads:** separate pools, threads or concurrency limits per dependency, so one slow dependency cannot exhaust everything (Lambda reserved concurrency, Cloud Run max instances, a semaphore per client).
5. **Fallbacks** for non-critical data (cache, defaults). Never fake a success for critical writes.
6. **Rate limiting and load shedding** at the edge and per tenant. Return 429 with Retry-After.
7. **Queue-based load leveling** for bursty work.
8. **Health checks:** liveness ("the process is not stuck") and readiness ("I can serve; dependencies are reachable"). Readiness must not cascade-fail on non-critical dependencies.

Libraries by stack:

| Stack | Libraries |
|---|---|
| Python | tenacity (retry), pybreaker/aiobreaker, httpx timeouts |
| TypeScript | cockatiel (retry, breaker, bulkhead, timeout), opossum, p-retry |
| PHP | Guzzle timeouts + retry middleware, ackintosh/ganesha |
| Java | Resilience4j |
| .NET | Polly / Microsoft.Extensions.Http.Resilience |
| Go | sony/gobreaker, failsafe-go |

**Verify** with tests or fault injection (Toxiproxy, WireMock delays) proving that the timeout fires, the breaker opens and the fallback is used.
