# ADR-NNNN: <Decision title>

- Status: Accepted <!-- Proposed | Accepted | Superseded by ADR-XXXX -->
- Date: YYYY-MM-DD
- Deciders: <names or roles>
- Kind: style | pattern | technology | decision

## Context
<The forces at play, in the project's own terms. What problem must be solved and why now.>

## Options
1. **<Option A>**: pros: … / cons: …
2. **<Option B>**: pros: … / cons: …
3. **Do nothing**: pros: … / cons: …

## Decision
<The chosen option, and the reason in one or two sentences.>

## Assumptions
This decision holds only while these drivers hold (keys from `.arch/arch.json`):

| Driver | Value at decision time |
|---|---|
| teams | 2 |
| deploy_independence | false |

## Revisit if
- active contributors >= 8, or CODEOWNERS lists >= 4 teams
- a context needs to deploy or scale independently
- <other observable threshold>

## Consequences
- Easier: …
- Harder: …
- Follow-up work: …
