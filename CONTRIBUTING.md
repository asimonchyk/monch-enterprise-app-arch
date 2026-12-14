# Contributing

Thanks for helping. The most valuable contributions are:
- **Patterns:** `plugins/arch/catalog/patterns/<id>.yaml`
- **Profiles:** languages, frameworks and clouds, in `plugins/arch/catalog/profiles/`
- **Recipes:** `plugins/arch/skills/patterns/references/recipes/`
- **Growth rules and doubts:** `scripts/arch.py`, `compute_advice` / `compute_doubts`

## Development setup
```bash
pip install pyyaml pytest
python tools/build_catalog.py          # validate patterns, rebuild catalog.json and docs/pattern-catalog.md
python -m pytest tests -q
claude plugin validate ./plugins/arch  # Claude Code manifest validation
claude plugin validate .               # marketplace validation
claude --plugin-dir ./plugins/arch     # try it in a session
```

## Adding a pattern
```yaml
id: transactional-outbox            # kebab-case, same as the file name
name: Transactional Outbox
category: data                      # style|ddd|application|data|integration|api|resilience|security|observability|delivery|testing|building-block
summary: One sentence.
use_when: When it pays off.
avoid_when: When it doesn't. Required: every pattern must say when NOT to use it.
requires: [domain-events]           # patterns that must be present for this one to work
complements: [idempotent-consumer]
conflicts: [distributed-transaction]
applies_to_styles: [any]
owner_agent: integration-engineer   # an agent in plugins/arch/agents/
detect: ['(?i)outbox']              # regexes that prove presence in code or manifests (keep them specific)
verification:                       # what tests must prove
  - Event row inserted in the same transaction as the aggregate
reference: references/data-consistency.md
```
Then add a library mapping to the relevant profiles (`libraries`), run `python tools/build_catalog.py`, and commit both the YAML and the generated files.

## Rules
- The engine stays **standard-library Python 3.9+**: no dependencies for users.
- Hooks must be fast (session start: a few seconds at most, cached) and must never fail a session.
- Recommendations need evidence and a "when not to" clause; prefer false negatives over noisy false positives.
- Keep skills short and procedural; put knowledge in `references/`.

## Releasing
1. Bump `version` in `plugins/arch/.claude-plugin/plugin.json`. Users stay on a version until it changes.
2. Update `CHANGELOG.md`.
3. Tag `vX.Y.Z`.
