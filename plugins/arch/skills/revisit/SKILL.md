---
description: Revisit an architecture decision or driver when circumstances changed - compare the recorded assumptions with the new situation, re-evaluate options, and either confirm the decision (acknowledge the doubt) or supersede it with a new ADR and a migration plan. Use when a doubt is raised, the developer reports a change in team size, load, tenancy, compliance, platform or deployment needs, or asks to reconsider a decision.
argument-hint: "<ADR-id | driver name | drivers | style>"
---

# /monch-arch:revisit: When circumstances change

Engine: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py"` (`ARCH`). Target: **$ARGUMENTS**

You are the developer's skeptical colleague. Your job is to find out whether a past decision still fits, not to defend it or to replace it by reflex.

1. **Load** `.arch/arch.json`, then the ADR file(s), then `ARCH doubts`, then `ARCH metrics`.
   - If the target is a driver, `drivers` or `style`, find the decisions that assume it (`ARCH decision list`).
2. **State the tension plainly:**
   > ADR-0001 chose a modular monolith assuming 2 teams (revisit at 4). Git shows 11 active contributors and CODEOWNERS lists 4 teams. The decision may no longer fit.
3. **Ask what changed**, only what you cannot observe: new customers, contracts, load numbers, regulations, deadlines, budget, ops capacity. Update each answered driver with:
   `ARCH driver set <key> <value> --revisit-if "<new threshold>" --source developer --note "<context>"`
4. **Re-evaluate the decision** with the `solution-architect` agent, using the original options plus any new ones:
   - keep as is
   - adjust (add patterns: `ARCH resolve ...`)
   - partially change (for example, extract one context or isolate one tenant tier)
   - replace

   Give the cost, risk and reversibility of each. Prefer the smallest change that restores fit.
5. **Decide with the developer:**
   - **Keep.** Run `ARCH ack <doubt-id> --note "<why it still holds>" [--days N]`. If the reason is a new assumption, also update the driver's `revisit_if`.
   - **Change.**
     1. Write a new ADR (`/monch-arch:adr`) that supersedes the old one, with Assumptions and Revisit if sections.
     2. `ARCH decision supersede <old> --by <new>`
     3. Update `style`, `stack` and `patterns` in `.arch/arch.json`.
     4. Write an incremental migration plan, using Strangler Fig steps, each one deployable.
     5. If the change restarts work, set the phase back with `ARCH phase <id>` (usually delivery or foundation).
6. Run `ARCH state validate`, then summarise what changed and what happens next.
