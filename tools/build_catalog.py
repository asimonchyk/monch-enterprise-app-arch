#!/usr/bin/env python3
"""Compile plugins/arch/catalog/patterns/*.yaml into catalog.json and validate the catalog.

Usage:
  python tools/build_catalog.py           # rebuild catalog.json
  python tools/build_catalog.py --check   # CI: fail if catalog.json is stale or invalid

Requires PyYAML (pip install pyyaml). The plugin itself only reads catalog.json,
so users never need PyYAML.
"""
import glob
import json
import os
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "arch")
CATALOG = os.path.join(PLUGIN, "catalog")
OUT = os.path.join(CATALOG, "catalog.json")

REQUIRED = ["id", "name", "category", "summary", "use_when", "avoid_when"]
CATEGORIES = {"style", "ddd", "application", "data", "integration", "api", "resilience",
              "security", "observability", "delivery", "testing", "building-block"}
LIST_FIELDS = ["requires", "complements", "conflicts", "applies_to_styles", "detect", "verification"]


def load_patterns():
    patterns, errors = [], []
    for path in sorted(glob.glob(os.path.join(CATALOG, "patterns", "*.yaml"))):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        name = os.path.basename(path)
        if not isinstance(data, dict):
            errors.append(f"{name}: not a mapping")
            continue
        for key in REQUIRED:
            if not data.get(key):
                errors.append(f"{name}: missing '{key}'")
        if data.get("id") and name != data["id"] + ".yaml":
            errors.append(f"{name}: file name must be <id>.yaml")
        if data.get("category") not in CATEGORIES:
            errors.append(f"{name}: unknown category '{data.get('category')}'")
        for key in LIST_FIELDS:
            data.setdefault(key, [])
            if not isinstance(data[key], list):
                errors.append(f"{name}: '{key}' must be a list")
        for rx in data["detect"]:
            try:
                re.compile(rx)
            except re.error as e:
                errors.append(f"{name}: bad detect regex {rx!r}: {e}")
        patterns.append(data)
    return patterns, errors


def validate_links(patterns):
    errors = []
    ids = {p["id"] for p in patterns}
    agents = {os.path.splitext(os.path.basename(a))[0] for a in glob.glob(os.path.join(PLUGIN, "agents", "*.md"))}
    for p in patterns:
        for key in ("requires", "complements", "conflicts"):
            for ref in p[key]:
                if ref not in ids:
                    errors.append(f"{p['id']}: {key} -> unknown pattern '{ref}'")
        for ref in p["conflicts"]:
            if ref in p["requires"]:
                errors.append(f"{p['id']}: '{ref}' is both required and conflicting")
        owner = p.get("owner_agent")
        if owner and agents and owner not in agents:
            errors.append(f"{p['id']}: owner_agent '{owner}' has no agents/{owner}.md")
        ref = p.get("reference")
        if ref and not os.path.exists(os.path.join(PLUGIN, "skills", "patterns", ref)):
            errors.append(f"{p['id']}: reference '{ref}' not found under skills/patterns/")
    with open(os.path.join(CATALOG, "stacks.json"), encoding="utf-8") as f:
        stacks = json.load(f)
    for sid, stack in stacks.items():
        for ref in stack["patterns"]:
            if ref not in ids:
                errors.append(f"stack {sid}: unknown pattern '{ref}'")
    for path in glob.glob(os.path.join(CATALOG, "profiles", "*.json")):
        with open(path, encoding="utf-8") as f:
            prof = json.load(f)
        for ref in prof.get("libraries", {}):
            if ref not in ids:
                errors.append(f"profile {prof['id']}: unknown pattern '{ref}' in libraries")
        for fw in prof.get("frameworks", []):
            for ref in list(fw.get("native_patterns", [])) + list(fw.get("libraries", {}).keys()):
                if ref not in ids:
                    errors.append(f"profile {prof['id']}/{fw['id']}: unknown pattern '{ref}'")
        rec = prof.get("recipes")
        if rec and not os.path.exists(os.path.join(PLUGIN, "skills", "patterns", rec)):
            errors.append(f"profile {prof['id']}: recipes '{rec}' not found")
    return errors


def build():
    patterns, errors = load_patterns()
    errors += validate_links(patterns)
    catalog = {"version": 1, "patterns": {p["id"]: p for p in patterns}}
    return catalog, errors


def catalog_markdown(catalog):
    stacks = json.load(open(os.path.join(CATALOG, "stacks.json"), encoding="utf-8"))
    titles = {"style": "Architecture styles", "ddd": "Domain-driven design", "application": "Application patterns",
              "data": "Data and consistency", "integration": "Enterprise integration", "api": "API and edge",
              "resilience": "Resilience", "security": "Security and multi-tenancy", "observability": "Observability",
              "delivery": "Delivery", "testing": "Testing", "building-block": "Building blocks"}
    lines = ["# Pattern catalog", "", "Generated from `plugins/arch/catalog/` by `tools/build_catalog.py`. Do not edit by hand.", "",
             "## Stacks", "", "| Id | Stack | Style | Fits |", "|---|---|---|---|"]
    for sid, st in stacks.items():
        lines.append(f"| {sid} | {st['name']}{' (default)' if st.get('default') else ''} | {st['style']} | {st['fits']} |")
    by_cat = {}
    for p in catalog["patterns"].values():
        by_cat.setdefault(p["category"], []).append(p)
    for cat_id, title in titles.items():
        rows = sorted(by_cat.get(cat_id, []), key=lambda p: p["id"])
        if not rows:
            continue
        lines += ["", f"## {title}", "", "| Pattern | Summary | Requires | Conflicts |", "|---|---|---|---|"]
        for p in rows:
            lines.append(f"| `{p['id']}`: {p['name']} | {p['summary']} | {', '.join(p['requires']) or '-'} | {', '.join(p['conflicts']) or '-'} |")
    return "\n".join(lines) + "\n"


def main():
    check = "--check" in sys.argv
    catalog, errors = build()
    if errors:
        print("Catalog errors:\n  " + "\n  ".join(errors))
        sys.exit(1)
    text = json.dumps(catalog, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    md_path = os.path.join(ROOT, "docs", "pattern-catalog.md")
    md = catalog_markdown(catalog)
    if check:
        current = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        current_md = open(md_path, encoding="utf-8").read() if os.path.exists(md_path) else ""
        if current != text or current_md != md:
            print("catalog.json or docs/pattern-catalog.md is stale: run python tools/build_catalog.py")
            sys.exit(1)
        print(f"Catalog OK: {len(catalog['patterns'])} patterns")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    os.makedirs(os.path.dirname(md_path), exist_ok=True)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Wrote {OUT} ({len(catalog['patterns'])} patterns)")


if __name__ == "__main__":
    main()
