---
description: One-screen snapshot of the recorded architecture - stack, style, contexts, drivers, decisions, implemented vs declared patterns, metrics, phase, open doubts and recommendations count. Use when the developer asks for the architecture status or summary.
---

# /monch-arch:status

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py" state show`, `... metrics`, `... next --json` and `... doubts --json`. Then show the snapshot:

```
<project>: stack <id> (<style>), phase <phase> <progress>
Profile:   <language/framework/platform>
Contexts:  name (lines, owner) ...
Drivers:   key = value (revisit if ...) ...
Decisions: ADR-x title [status] ...
Patterns:  implemented: ...   declared only: ...
Health:    violations <n>, cycles <n>, doubts <n>, recommendations <n>
Next:      <first next action>
```

Keep it on one screen. Offer `/monch-arch:next`, `/monch-arch:evolve` or `/monch-arch:revisit` depending on what stands out.
