---
description: Explain an architecture pattern in the context of this project - what it is, where it already exists or would live in this codebase, the library for this stack, trade-offs, and when not to use it. Use when the developer asks what a pattern is, why it's used here, or how it would apply.
argument-hint: "<pattern-id or name>"
---

# /monch-arch:explain

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py" show $ARGUMENTS`. If the name doesn't match, the engine suggests ids.
2. Read the pattern's reference file under `${CLAUDE_PLUGIN_ROOT}/skills/patterns/`, and the recipe for the project's language.
3. Search the codebase for where the pattern already exists, using the `detect` regexes and the names in `.arch/arch.json`, or for where it would live.
4. Answer in at most about 15 lines:
   - **In this repo:** a concrete location, or where it would go
   - **How it works here:** the flow, using the project's own names
   - **Library:** the one for this language, framework and cloud
   - **Trade-offs:** what it costs
   - **Don't use it for:** from `avoid_when`
   - **Related:** requires, complements, conflicts
5. Offer `/monch-arch:add <id>` if the pattern isn't present and would help.
