---
description: Write an Architecture Decision Record with context, options, decision, consequences, the assumptions (drivers) it depends on and explicit revisit conditions, and register it so the plugin can raise doubts when those assumptions change. Use when a significant architecture decision is made or the developer asks for an ADR.
argument-hint: "<decision title>"
---

# /monch-arch:adr

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`).

1. Get the next id with `ARCH decision next-id`, which returns something like `ADR-0007`.
2. Fill in `${CLAUDE_PLUGIN_ROOT}/templates/adr.md` and save it as `docs/adr/<NNNN>-<kebab-title>.md`. Rules:
   - **Context**: the forces, in the project's own terms.
   - **Options**: at least two, each with pros and cons. "Do nothing" counts as an option.
   - **Assumptions**: list the driver keys from `.arch/arch.json` the decision depends on, with their current values. If a needed driver is missing, record it first: `ARCH driver set <key> <value> --revisit-if "<cond>"`.
   - **Revisit if**: concrete, observable thresholds. "If active contributors >= 8" is good. "If it becomes a problem" is not.
   - **Consequences**: what gets easier, what gets harder, and the follow-up work.
3. Register it:

   ```
   ARCH decision add --id ADR-0007 --title "<title>" --file docs/adr/0007-....md --kind <style|pattern|technology|decision> --patterns <ids> --assumes <driver keys> [--review-by YYYY-MM-DD]
   ```

4. If the ADR supersedes another, run `ARCH decision supersede <old> --by <new>`, and mark the old file as "Superseded by".
