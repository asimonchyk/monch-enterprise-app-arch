---
description: Production readiness review for the hardening and release phases - resilience, security and threat model, observability, SLOs, performance against the recorded load drivers, data safety, rollout and rollback, on AWS, GCP, Kubernetes or VMs. Use before go-live, before a major release, or when the developer asks if the system is production ready.
---

# /monch-arch:ready: Hardening and release

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`).

1. Run `ARCH next` (the hardening or release items with evidence), `ARCH metrics --fresh` and `ARCH detect` (the platform).
2. Run three reviews in parallel through agents, each given `.arch/arch.json` and the relevant code:
   - **`sre`**:
     - timeouts, retries, circuit breakers, bulkheads
     - health probes, RED metrics, tracing, SLOs and alerts
     - capacity against the `peak_rps` driver
     - backups and restore
     - rollout (canary, blue-green, Lambda aliases, Cloud Run traffic split) and rollback
     - runbooks
   - **`security-engineer`**:
     - a threat model (STRIDE over the context map)
     - authentication and authorization, and tenant isolation
     - secrets, least-privilege IAM per service or function
     - input validation, dependency vulnerabilities, audit log
     - compliance drivers
   - **`test-engineer`**:
     - coverage of critical flows
     - contract tests between deployables
     - integration tests on real infrastructure
     - a load-test plan using the recorded drivers
3. Merge the results into one checklist:

   ```
   Go / no-go
   Blockers (must fix): ...
   Should fix before launch: ...
   Accept with an owner and a date: ...
   Evidence: <file or test for each passing item>
   ```

   Write it to `docs/readiness/<date>.md`.
4. For manual items confirmed by the developer (threat model, load test, backup, rollback, on-call), run `ARCH done <phase.item>`.
5. When the hardening items are done, suggest `ARCH phase release`. After go-live, suggest `ARCH phase evolution` and `ARCH baseline`.
