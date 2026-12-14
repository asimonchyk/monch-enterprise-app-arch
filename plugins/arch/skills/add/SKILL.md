---
description: Add an architecture pattern (outbox, saga, circuit breaker, CQRS, multi-tenancy, architecture tests, Step Functions workflow and so on) to the project safely - resolves required patterns, detects conflicts with recorded patterns and framework defaults, picks the right library for the detected language, framework and cloud, implements it with tests, and records it. Use when the developer asks to add, introduce or implement a pattern.
argument-hint: "<pattern-id or description> [more...]"
---

# /monch-arch:add: Add a pattern safely

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`). Requested: **$ARGUMENTS**

1. **Identify the pattern ids.** If the developer described a problem instead ("we charge twice when the provider times out"), map it to patterns using `${CLAUDE_PLUGIN_ROOT}/skills/patterns/SKILL.md`, and confirm the mapping. Use `ARCH list` and `ARCH show <id>` to check the ids.
2. **Resolve.** Run `ARCH resolve <ids...>` and read:
   - `to_add`: the requested patterns plus everything they require, in dependency order
   - `conflicts`: with recorded patterns, or with framework defaults (for example, Django/Laravel ORMs are Active Record)
   - `libraries`: concrete libraries or managed services for this project's language, framework and cloud
   - `references` and `recipes`: read them before writing code
3. **Explain the plan briefly:** what will be added and why each dependency is needed. For each conflict, give the options (a scoped exception recorded in an ADR, a different pattern, or superseding a decision). Ask only when there is a real conflict or a real choice, such as orchestration vs choreography, or which library. Otherwise proceed.
4. **Check that the drivers fit.** If a pattern contradicts a recorded driver, such as adding a saga while `messaging=false`, say so and offer `/monch-arch:revisit` first.
5. **Implement.** Delegate to the owner agent named in `owners`, giving it the reference, the recipe and the library choice. Every pattern ships with:
   - code in the right layer
   - configuration
   - tests that prove the catalog's `verification` points
   - a short note in `ARCHITECTURE.md` if it changes how modules interact
6. **Record:**
   - If the pattern is significant (it changes consistency, style, tenancy or security), write an ADR using `/monch-arch:adr`.
   - `ARCH implemented <ids...>` marks the patterns as present in the code.
   - Run `ARCH check <changed files>` and the test suite.
7. **Report:** the patterns added, the files touched, the tests, and any follow-ups (for example: "consumers in billing still need the inbox").
