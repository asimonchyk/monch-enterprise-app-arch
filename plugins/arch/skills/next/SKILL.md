---
description: Tell the developer where the project is in its lifecycle (inception, foundation, delivery, hardening, release, evolution), what is done, what is missing, open doubts about earlier decisions, and the next concrete step. Use when the developer asks "what's next", "where are we", "what should I do now", or at the start of a working session on a project with .arch/arch.json.
argument-hint: "[done <phase.item> | phase <id>]"
---

# /monch-arch:next: Lead the developer

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`).

## Arguments
- `done <phase.item>`: the developer confirms a manual item, such as `foundation.skeleton`. Run `ARCH done <key>`, confirm, and show the new state.
- `phase <id>`: move to a phase. Before moving forward, check that `ARCH next` shows the current phase complete. If it isn't, list what would be skipped and ask for confirmation. Run `ARCH phase <id> --note "<why>"`.
- No argument: show the guidance below.

## Guidance
1. Run `ARCH next` (add `--fresh` if the developer says the code changed a lot).
2. Present it compactly:

```
Phase: <name> (<done>/<total>). <goal>
Done:     ...
Missing:  ...  (how)
Doubts:   <n>: <one-line each, with the decision affected>
Next:     1. ...  2. ...  3. ...
```

3. **Doubts come first.** When `ARCH doubts` lists something, explain it in plain words: what was assumed, what the repository shows now, which decision is at risk. Ask whether circumstances changed. Offer `/monch-arch:revisit <ADR>` and never decide for the developer.
4. Offer to start the first next action right away. For example: "Shall I add the architecture tests now?", or "Shall I design the next feature with /monch-arch:feature?"
5. When all items of the phase are done, propose the next phase and explain what it will focus on.
6. Carried-over items from earlier phases are risks. Mention them once per session; don't nag.

Phases, and the commands that drive them:

| Phase | Driven by |
|---|---|
| inception | `/monch-arch:init` |
| foundation | `/monch-arch:add`, `/monch-arch:next` |
| delivery | `/monch-arch:feature`, `/monch-arch:review` |
| hardening and release | `/monch-arch:ready` |
| evolution | `/monch-arch:evolve`, `/monch-arch:revisit` |

The engine evaluates each item from evidence: files, patterns detected in code, recorded state, or manual confirmation.
