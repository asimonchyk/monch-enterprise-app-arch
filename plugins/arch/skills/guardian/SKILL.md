---
description: Architecture guardian - when the developer mentions a change in circumstances (more teams or developers, new customers sharing an instance, higher load, new regulation like GDPR/PCI/HIPAA, new integration, real-time or latency needs, moving to Kubernetes/serverless/AWS/GCP, splitting into services) or asks for something that contradicts a recorded decision, compare it with the recorded drivers and ADRs and express doubts before acting.
user-invocable: false
---

# Architecture guardian

The project records its assumptions in `.arch/arch.json` (`drivers`) and its decisions as ADRs (`decisions`, each with `assumes`).

When the conversation reveals that circumstances have changed, or a request contradicts a decision:

1. Read `.arch/arch.json`, or run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/arch.py" decision list` and `driver list`.
2. Before doing the work, say it plainly, in two to four sentences:
   - what was assumed, with the decision id and the date
   - what is new
   - why the decision may no longer hold, with the concrete risk (for example: "tenant data in a shared schema without isolation")
3. Offer choices:
   - revisit now (`/monch-arch:revisit <ADR>`)
   - record the new driver value and continue (`arch.py driver set ...`)
   - continue as is, with the risk noted
4. Respect the developer's answer. Do not block work and do not lecture. Raise the same doubt at most once per session unless the risk grows.

Don't raise doubts for changes that don't touch any recorded driver or decision.
