---
description: Growth advisor - analyse how the application has grown (size, contexts, contributors, change coupling, cycles, deployables, serverless functions, messaging, tenancy) and propose a prioritised architecture evolution roadmap, including when to split or merge contexts, extract services, or consolidate. Use when the developer asks how to improve or scale the architecture, about technical debt, or monthly in the evolution phase.
---

# /monch-arch:evolve: Architecture growth advisor

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`).

1. Run `ARCH metrics --fresh`, `ARCH advise --json`, `ARCH doubts --json` and `ARCH next`.
2. Delegate the analysis to the **`evolution-advisor`** agent. Give it the outputs, `.arch/arch.json` and the ADRs. It checks every recommendation against the code, because the engine's signals are heuristics, and it discards false positives with a reason.
3. Present a roadmap, not a list of complaints:

```
Where you are: <style>, <n> contexts, <loc> lines, <contributors> contributors, <deployables>/<functions>
What changed since baseline (<date>): ...
Doubts about decisions: ... (each -> /monch-arch:revisit ADR-x)

Now (high value, low effort):
  1. <recommendation>: why, evidence, first step
Next (plan it):
  2. ...
Later / watch (thresholds that will trigger it):
  3. ...
Not recommended now: <tempting moves that the drivers don't justify, e.g. "extracting services: 5 contributors">
```

4. Each item names the patterns involved and the command that starts it (`/monch-arch:add`, `/monch-arch:revisit`, `/monch-arch:feature`).
5. After discussing with the developer:
   - `ARCH dismiss <id> --days 90` for recommendations they reject (record why in the conversation)
   - `ARCH mark evolve`
   - `ARCH baseline`, only if the developer agrees that the current state is the new normal
