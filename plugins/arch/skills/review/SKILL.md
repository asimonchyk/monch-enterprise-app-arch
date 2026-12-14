---
description: Independent architecture review of the codebase (or a path) against the recorded architecture - layer and boundary violations, missing idempotency or outbox, unprotected remote calls, tenant leaks, untested patterns, drift from ADRs - with prioritised findings and fixes. Use when the developer asks for an architecture review, before a release, or after large changes.
argument-hint: "[path]"
---

# /monch-arch:review

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`).

1. Gather the facts:
   - `ARCH check $ARGUMENTS`: rule violations, or the whole repository when no path is given
   - `ARCH metrics --fresh`
   - `ARCH doubts`
   - `ARCH advise`
2. Delegate to the **`architecture-reviewer`** agent. It hasn't seen the code being written, so the review is independent. Give it:
   - the path
   - the facts above
   - `.arch/arch.json`
   - the ADR list
   
   Ask it for findings ranked High, Medium or Low. Each finding needs file:line evidence, the decision or rule it breaks, and a concrete fix.
3. Present the findings as a table: severity | finding | where | fix. Put doubts (stale decisions) in their own section at the top.
4. Record the result:
   - `ARCH mark review --clean` if there are no High findings
   - `ARCH mark review` otherwise
5. Offer to fix the High findings now, one at a time. Fixes go through normal edits, so guardrails apply.
