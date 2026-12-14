# Language, framework and cloud profiles

Profiles are stored in `plugins/arch/catalog/profiles/*.json`. The engine picks them up from manifest files, and `/monch-arch:init` saves them to `.arch/arch.json` under `profile`. If a profile shows up later that wasn't recorded, the plugin raises a doubt.

| Profile | Detected from | Frameworks / services | Architecture-test tool |
|---|---|---|---|
| python | pyproject.toml, requirements*.txt, setup.py, Pipfile | Django, FastAPI, Flask | import-linter |
| typescript | package.json | NestJS, Express/Fastify/Koa, Next.js | dependency-cruiser / eslint-plugin-boundaries |
| php | composer.json (+ PSR-4 for namespaces) | Laravel, Symfony | Deptrac / PHPat / Pest arch |
| java | pom.xml, build.gradle(.kts) | Spring Boot | ArchUnit / Spring Modulith |
| dotnet | *.csproj, *.sln | ASP.NET Core | NetArchTest |
| go | go.mod | (none) | go-arch-lint / depguard |
| aws | serverless.yml, SAM template.yaml, cdk.json, *.tf with the AWS provider, copilot | Lambda, ECS/EKS/App Runner | (none) |
| gcp | app.yaml, cloudbuild.yaml, firebase.json, *.tf with the Google provider, skaffold/service.yaml | Cloud Run functions, Cloud Run/GKE | (none) |

## Profile format
```json
{
  "id": "python",
  "kind": "platform",                    // only for clouds/platforms
  "name": "Python",
  "extensions": [".py"],                 // source files this profile parses
  "manifests": ["pyproject.toml"],       // globs at the root and up to two levels deep
  "detect_any": ["..."],                 // platforms: tokens that must appear in a manifest
  "import_style": "dotted",              // dotted | path | namespace
  "domain_forbidden": ["django", "sqlalchemy"],
  "arch_test": {"tool": "import-linter", "detect": "import-linter", "config_file": ".importlinter", "run": "lint-imports"},
  "test_infra": "pytest + testcontainers-python",
  "layout": "src/<package>/<context>/{domain,application,adapters}",
  "recipes": "references/recipes/python.md",
  "libraries": { "<pattern-id>": "library or managed service" },     // profile-wide (clouds)
  "frameworks": [
    {
      "id": "django", "name": "Django",
      "detect": ["django"],               // substrings searched in the manifests
      "native_patterns": ["active-record"],   // patterns the framework applies by default (used in conflict checks)
      "domain_forbidden": ["django"],
      "layout": "...", "notes": "...",
      "libraries": { "transactional-outbox": "..." }
    }
  ]
}
```

## Adding a language, framework or cloud
1. Create or extend `plugins/arch/catalog/profiles/<id>.json`.
2. If it's a new language, teach the import parser in `scripts/arch.py`: add the extension to `parse_imports`, and to `ProjectModel.resolve` if the language resolves paths.
3. Add `plugins/arch/skills/patterns/references/recipes/<id>.md` with the layout, an aggregate, the outbox, tenant context, resilience and the architecture-test configuration.
4. Add a test in `tests/test_engine.py` with a small fixture repository.
5. Run `python tools/build_catalog.py --check` and `python -m pytest tests`.
