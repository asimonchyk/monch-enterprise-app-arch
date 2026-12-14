# Lifecycle

The project's phase is stored in `.arch/arch.json` (`phase`, `phase_history`, `lifecycle.done`). `/monch-arch:next` checks the current phase's checklist against evidence and lists anything left unfinished from earlier phases. It then suggests what to do next, in this order: open doubts, carried-over items, phase items, and high-severity growth recommendations.

| Phase | Items (evidence) |
|---|---|
| **Inception** | vision (`ARCHITECTURE.md`) · drivers (≥ 4 recorded) · contexts · stack · ADRs |
| **Foundation** | module per context (paths exist) · CI config · architecture tests · OIDC · structured logs / correlation ids · health endpoints · migrations · walking skeleton deployed (manual) |
| **Delivery** | features designed with `/monch-arch:feature` · outbox + idempotent consumers (if messaging) · integration tests on real infrastructure · contract tests (if distributed) · a clean `/monch-arch:review` |
| **Hardening** | timeouts + retries, circuit breakers (if HTTP clients) · secrets management · tracing (if distributed) · RED metrics · threat model, load test, backup/restore (manual) · runbooks |
| **Release** | gradual rollout (canary or flags) · SLOs · rollback rehearsed, on-call (manual) |
| **Evolution** | advisor reviewed ≤ 31 days ago · no open doubts · review ≤ 31 days ago |

Commands:
- `/monch-arch:next`: the current state and next steps
- `/monch-arch:next done <phase.item>`: confirm a manual item, e.g. `release.rollback`
- `/monch-arch:next phase <id>`: move phases (asks before skipping unfinished items)
- Revisiting a decision can move the project back to Delivery or Foundation.

The phases and their items are defined in `plugins/arch/catalog/lifecycle.json`. Evidence can be `file` (glob), `state` / `state_min`, `pattern` / `any_pattern` / `all_patterns` (found in code or confirmed with `arch.py implemented`), `context_paths`, `recent`, `no_doubts` or `manual`. If an item has a `when` (`broker`, `distributed`, `http`), it only counts when that condition is true.
