#!/usr/bin/env python3
"""arch: engine of the Enterprise Architecture Patterns plugin for Claude Code.

Pure standard library, Python 3.9+. Used by hooks (session start, prompt, post-edit)
and by the plugin's skills through the Bash tool.

Project state lives in the developer's repository:
  .arch/arch.json      architecture state (commit it)
  .arch/cache/         metrics cache and per-session notes (git-ignored)

Run `python3 arch.py --help` for commands.
"""
import argparse
import datetime as _dt
import fnmatch
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

PLUGIN_ROOT = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_DIR = os.path.join(PLUGIN_ROOT, "catalog")
STATE_REL = os.path.join(".arch", "arch.json")
CACHE_REL = os.path.join(".arch", "cache")

SKIP_DIRS = {".git", "node_modules", "vendor", "target", "build", "dist", "out", "bin", "obj", ".venv", "venv",
             "env", "__pycache__", ".idea", ".vscode", ".gradle", ".next", ".nuxt", "coverage", ".mypy_cache",
             ".pytest_cache", ".tox", ".terraform", ".arch", "storage", "var", "public", "static", ".svelte-kit",
             "site-packages", ".cache", "tmp", "logs"}
AUX_EXT = {".json", ".yaml", ".yml", ".toml", ".xml", ".gradle", ".kts", ".properties", ".ini", ".cfg", ".neon",
           ".lock", ".csproj", ".props", ".tf", ".conf", ".env.example", ".txt", ".mod", ".cjs"}
AUX_NAMES = {"Dockerfile", "Makefile", "Procfile", "Jenkinsfile", "requirements.txt", "Pipfile", "go.mod"}

LAYERS = {
    "domain": {"domain", "model", "models_domain", "entities", "entity"},
    "application": {"application", "usecases", "use_cases", "use-cases", "usecase", "commands", "queries", "handlers"},
    "adapters": {"adapters", "adapter", "infrastructure", "infra", "persistence", "web", "http", "api", "ui",
                 "controllers", "controller", "messaging", "rest", "graphql", "cli", "console", "db", "database"},
}
DEFAULT_PUBLIC = {"public", "facade", "facades", "contracts", "contract", "published", "events",
                  "integration_events", "integrationevents", "spi", "port_public"}
DEFAULT_EXEMPT = ["*/test/*", "*/tests/*", "*/__tests__/*", "*.spec.*", "*.test.*", "*Test.php", "*Tests.cs",
                  "*Test.java", "*_test.go", "*/test_*.py", "*/conftest.py", "*/migrations/*", "*/database/migrations/*",
                  "*main.ts", "*app.module.ts", "*ServiceProvider.php", "*/settings.py", "*/settings/*", "*wsgi.py",
                  "*asgi.py", "*manage.py", "*Program.cs", "*Startup.cs", "*Kernel.php", "*/config/*",
                  "*/bootstrap/*", "*Application.java", "*Application.kt", "*/cmd/*", "*/composition/*"]

SIGNALS = {
    "broker": re.compile(r"(?i)kafka|rabbitmq|\bamqp|\bsqs\b|\bsns\b|pubsub|\bnats\b|servicebus|eventhub|bullmq|"
                         r"\bcelery\b|symfony/messenger|ShouldQueue|masstransit|nservicebus|redis\s*streams"),
    "http_client": re.compile(r"RestTemplate|WebClient|HttpClient|\baxios\b|\bfetch\(|requests\.(?:get|post|put|patch|delete)\(|"
                              r"httpx\.|aiohttp|GuzzleHttp|Http::(?:get|post|put|patch|delete)|curl_init|\bgot\(|undici|"
                              r"Feign|RestClient\b"),
    "tenant": re.compile(r"(?i)tenant_?id|tenantId|current_?tenant|\btenants?\b"),
    "compliance": re.compile(r"(?i)\bgdpr\b|\bpii\b|\bpci\b|hipaa|\bsox\b|data.?residency|right.to.be.forgotten"),
    "function_defs": re.compile(r"AWS::Serverless::Function|AWS::Lambda::Function|aws_lambda_function|new\s+(?:lambda\.)?(?:Function|NodejsFunction|PythonFunction)\(|"
                                r"google_cloudfunctions2?_function|functions_framework|functions\.(?:http|cloudEvent)\("),
    "lambda_invoke": re.compile(r"InvokeCommand|lambda_client\.invoke|\.invoke\(\s*\{?\s*FunctionName|Lambda\(\)\.invoke|invokeAsync\(|"
                               r"https?://[\w.-]+\.cloudfunctions\.net|https?://[\w.-]+\.run\.app/|\.lambda-url\.[\w-]+\.on\.aws"),
    "publish": re.compile(r"(?i)\.publish\(|\.send\(\s*['\"][\w.-]+['\"]|producer\.send|kafkaTemplate|eventBus\.|"
                          r"dispatch\(\s*new\s+\w+Event|event\(\s*new\s+\w+|emit\(\s*['\"]\w+"),
}
COMPLIANCE_WORDS = {"gdpr": r"(?i)\bgdpr\b|right.to.be.forgotten", "pii": r"(?i)\bpii\b", "pci": r"(?i)\bpci\b",
                    "hipaa": r"(?i)hipaa", "sox": r"(?i)\bsox\b", "data-residency": r"(?i)data.?residency"}

PROMPT_CATEGORIES = [
    ("teams", r"(?i)\b\d+\s+(teams|developers|devs|engineers|squads)\b|\bnew team\b|\bhir(e|ed|ing)\b|\bsquads?\b|\bteam (size|growth)\b|\bonboard",
     ["teams", "active_contributors"]),
    ("scale", r"(?i)\b\d[\d,.]*\s*(k|m|million|thousand|billion)?\s*(rps|req/s|requests|users|tps|orders|events|messages)\b|\btraffic\b|\bpeak\b|\bscal(e|ing)\b|\bspikes?\b|black friday|\bthroughput\b",
     ["peak_rps", "users", "data_volume"]),
    ("tenancy", r"(?i)tenan|\bsaas\b|white.?label|per.?customer|each customer|customers?\b.{0,40}\b(share|same instance|one instance|single instance|same database)|multi.?customer|\bb2b\b",
     ["tenancy"]),
    ("compliance", r"(?i)gdpr|\bpci\b|hipaa|\bsox\b|iso ?27001|\baudit|complian|regulat|data residency|right to be forgotten|\bpii\b",
     ["compliance"]),
    ("deployment", r"(?i)deploy\w* (independent|separate)|release cadence|separate (service|deploy)|kubernetes|\bk8s\b|split (it |this )?(into|out)|extract\w* .{0,30}service|microservice",
     ["deploy_independence", "style"]),
    ("messaging", r"(?i)kafka|rabbit|\bqueues?\b|event bus|\basync|webhooks?|pub/?sub|\bevents? (stream|driven)",
     ["messaging"]),
    ("integration", r"(?i)legacy|\berp\b|\bsap\b|salesforce|mainframe|third.?party|partner api|integrat",
     ["integrations"]),
    ("latency", r"(?i)real.?time|latency|millisecond|\b\d+\s?ms\b|\bsla\b",
     ["latency"]),
    ("availability", r"(?i)99\.9|uptime|availability|failover|multi.?region|disaster recovery|\brto\b|\brpo\b",
     ["availability"]),
]


# --------------------------------------------------------------------------------------------- utils

def today():
    return _dt.date.today().isoformat()


def days_since(iso):
    try:
        return (_dt.date.today() - _dt.date.fromisoformat(str(iso)[:10])).days
    except Exception:
        return None


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def read_text(path, limit=400_000):
    try:
        with open(path, "rb") as f:
            data = f.read(limit)
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def git(root, *args, timeout=10):
    try:
        out = subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True, timeout=timeout)
        return out.stdout if out.returncode == 0 else ""
    except Exception:
        return ""


def find_root(explicit=None):
    if explicit:
        return os.path.abspath(explicit)
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and os.path.isdir(env):
        return env
    top = git(os.getcwd(), "rev-parse", "--show-toplevel").strip()
    return top or os.getcwd()


def rel(root, path):
    p = os.path.relpath(os.path.abspath(path), root)
    return p.replace(os.sep, "/")


def option(name, default):
    return (os.environ.get("CLAUDE_PLUGIN_OPTION_" + name.upper()) or default).strip().lower()


# --------------------------------------------------------------------------------------------- catalog

class Catalog:
    def __init__(self):
        self.patterns = (load_json(os.path.join(CATALOG_DIR, "catalog.json"), {}) or {}).get("patterns", {})
        self.stacks = load_json(os.path.join(CATALOG_DIR, "stacks.json"), {}) or {}
        self.growth = load_json(os.path.join(CATALOG_DIR, "growth.json"), {}) or {}
        self.lifecycle = load_json(os.path.join(CATALOG_DIR, "lifecycle.json"), {"phases": []}) or {"phases": []}
        self.profiles = {}
        for path in sorted(glob.glob(os.path.join(CATALOG_DIR, "profiles", "*.json"))):
            prof = load_json(path)
            if prof:
                self.profiles[prof["id"]] = prof
        self.ext_profile = {}
        for prof in self.profiles.values():
            for ext in prof.get("extensions", []):
                self.ext_profile.setdefault(ext, prof["id"])
        self._detect = {pid: [re.compile(rx) for rx in p.get("detect", [])]
                        for pid, p in self.patterns.items() if p.get("detect")}

    def phase_ids(self):
        return [p["id"] for p in self.lifecycle["phases"]]

    def stack_patterns(self, sid):
        st = self.stacks.get(sid)
        if not st:
            return []
        pats = list(st.get("patterns", []))
        if st.get("extends"):
            pats = self.stack_patterns(st["extends"]) + [p for p in pats if p not in self.stack_patterns(st["extends"])]
        return pats


CAT = None


def cat():
    global CAT
    if CAT is None:
        CAT = Catalog()
    return CAT


# --------------------------------------------------------------------------------------------- state

def state_path(root):
    return os.path.join(root, STATE_REL)


def load_state(root):
    return load_json(state_path(root))


def save_state(root, state):
    state["updated"] = today()
    save_json(state_path(root), state)
    gi = os.path.join(root, ".arch", ".gitignore")
    if not os.path.exists(gi):
        with open(gi, "w") as f:
            f.write("cache/\n")


def thresholds(state):
    t = dict(cat().growth)
    t.update((state or {}).get("thresholds", {}) or {})
    return t


def declared(state):
    return set((state or {}).get("patterns", []) or [])


def lifecycle_state(state):
    return state.setdefault("lifecycle", {}) if state is not None else {}


def new_state(root, name, stack=None):
    profiles = detect_profiles(root)
    style = cat().stacks.get(stack, {}).get("style") if stack else None
    return {
        "version": 1,
        "project": {"name": name, "description": ""},
        "profile": profiles,
        "phase": "inception",
        "phase_history": [{"phase": "inception", "entered": today()}],
        "stack": stack,
        "style": style,
        "contexts": [],
        "patterns": cat().stack_patterns(stack) if stack else [],
        "patterns_implemented": [],
        "drivers": {},
        "decisions": [],
        "features": [],
        "rules": {"exempt": [], "domain_forbidden": []},
        "thresholds": {},
        "baseline": {},
        "lifecycle": {"done": []},
        "advisor": {"dismissed": {}},
        "doubts_ack": {},
        "created": today(),
        "updated": today(),
    }


def validate_state(state):
    errors, warnings = [], []
    c = cat()
    if not isinstance(state, dict):
        return ["state is not a JSON object"], []
    if not (state.get("project") or {}).get("name"):
        errors.append("project.name is required")
    if state.get("phase") not in c.phase_ids():
        errors.append(f"phase must be one of {c.phase_ids()}")
    if state.get("stack") and state["stack"] not in c.stacks and state["stack"] != "custom":
        errors.append(f"unknown stack '{state['stack']}' (use {', '.join(c.stacks)} or custom)")
    for i, ctx in enumerate(state.get("contexts", []) or []):
        if not isinstance(ctx, dict) or not ctx.get("name") or not ctx.get("path"):
            errors.append(f"contexts[{i}] needs name and path")
    for pid in state.get("patterns", []) or []:
        if pid not in c.patterns:
            warnings.append(f"pattern '{pid}' is not in the catalog")
    for key, d in (state.get("drivers") or {}).items():
        if not isinstance(d, dict) or "value" not in d:
            errors.append(f"drivers.{key} must be an object with 'value'")
        elif d.get("revisit_if") and not parse_condition(d["revisit_if"]):
            errors.append(f"drivers.{key}.revisit_if '{d['revisit_if']}' is not like '>= 4', '!= single', 'changed'")
    ids = set()
    for i, d in enumerate(state.get("decisions", []) or []):
        if not d.get("id") or not d.get("title"):
            errors.append(f"decisions[{i}] needs id and title")
        if d.get("id") in ids:
            errors.append(f"duplicate decision id {d.get('id')}")
        ids.add(d.get("id"))
        for a in d.get("assumes", []) or []:
            if a not in (state.get("drivers") or {}):
                warnings.append(f"{d.get('id')} assumes driver '{a}' which is not recorded")
    if not state.get("drivers"):
        warnings.append("no drivers recorded: doubts cannot be detected")
    return errors, warnings


# --------------------------------------------------------------------------------------------- profiles

def _find_manifests(root, patterns, depth=2):
    found = []
    for pat in patterns:
        found += glob.glob(os.path.join(root, pat))
        if depth >= 1:
            for sub in glob.glob(os.path.join(root, "*", pat)) + (glob.glob(os.path.join(root, "*", "*", pat)) if depth >= 2 else []):
                parts = set(rel(root, sub).split("/"))
                if not parts & SKIP_DIRS:
                    found.append(sub)
    return sorted(set(found))


_PROFILE_CACHE = {}


def detect_profiles(root):
    if root in _PROFILE_CACHE:
        return _PROFILE_CACHE[root]
    result = _detect_profiles(root)
    _PROFILE_CACHE[root] = result
    return result


def _detect_profiles(root):
    result = []
    for prof in cat().profiles.values():
        manifests = _find_manifests(root, prof.get("manifests", []))
        if prof["id"] == "typescript":
            manifests = [m for m in manifests if "node_modules" not in m]
        if not manifests:
            continue
        text = "\n".join(read_text(m, 200_000) for m in manifests[:20]).lower()
        if prof.get("detect_any") and not any(tok.lower() in text for tok in prof["detect_any"]):
            continue
        fws = [fw["id"] for fw in prof.get("frameworks", [])
               if any(tok.lower() in text for tok in fw.get("detect", []))]
        entry = {"language": prof["id"], "frameworks": fws}
        if prof.get("kind") == "platform":
            entry["kind"] = "platform"
        result.append(entry)
    return result


def effective_profiles(state, root):
    profs = (state or {}).get("profile") or detect_profiles(root)
    return profs


def framework_defs(state, root):
    out = []
    for p in effective_profiles(state, root):
        prof = cat().profiles.get(p.get("language"))
        if not prof:
            continue
        if prof.get("libraries"):
            out.append((prof, {"id": prof["id"], "name": prof["name"], "libraries": prof["libraries"],
                               "native_patterns": prof.get("native_patterns", [])}))
        for fw in prof.get("frameworks", []):
            if fw["id"] in p.get("frameworks", []):
                out.append((prof, fw))
    return out


_FORBIDDEN_CACHE = {}


def domain_forbidden(state, root, profile_id):
    key = (root, profile_id, id(state))
    if key not in _FORBIDDEN_CACHE:
        _FORBIDDEN_CACHE[key] = _domain_forbidden(state, root, profile_id)
    return _FORBIDDEN_CACHE[key]


def _domain_forbidden(state, root, profile_id):
    prof = cat().profiles.get(profile_id) or {}
    forb = list(prof.get("domain_forbidden", []))
    for p in effective_profiles(state, root):
        if p.get("language") == profile_id:
            for fw in prof.get("frameworks", []):
                if fw["id"] in p.get("frameworks", []):
                    forb += fw.get("domain_forbidden", [])
    forb += ((state or {}).get("rules") or {}).get("domain_forbidden", []) or []
    return sorted(set(forb))


# --------------------------------------------------------------------------------------------- imports

RX = {
    "java": re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)", re.M),
    "cs": re.compile(r"^\s*(?:global\s+)?using\s+(?:static\s+)?(?:\w+\s*=\s*)?([\w.]+)\s*;", re.M),
    "py": re.compile(r"^\s*(?:from\s+(\.*[\w.]*)\s+import|import\s+([\w.]+(?:\s*,\s*[\w.]+)*))", re.M),
    "php": re.compile(r"^\s*use\s+(?:function\s+|const\s+)?\\?([\w\\]+)", re.M),
    "ts": re.compile(r"""(?:import|export)\s[^'";]*?from\s*['"]([^'"]+)['"]|import\s*['"]([^'"]+)['"]|"""
                     r"""require\(\s*['"]([^'"]+)['"]\s*\)|import\(\s*['"]([^'"]+)['"]\s*\)"""),
    "go_single": re.compile(r'^\s*import\s+(?:\w+\s+)?"([^"]+)"', re.M),
    "go_block": re.compile(r"^\s*import\s*\(([^)]*)\)", re.M | re.S),
}


def parse_imports(text, ext):
    """Return raw import strings for a source file."""
    out = []
    if ext in (".java", ".kt", ".scala"):
        out = RX["java"].findall(text)
    elif ext == ".cs":
        out = RX["cs"].findall(text)
    elif ext == ".py":
        for a, b in RX["py"].findall(text):
            if a:
                out.append(a)
            elif b:
                out += [x.strip() for x in b.split(",")]
    elif ext == ".php":
        out = [m.rstrip("\\") for m in RX["php"].findall(text)]
    elif ext in (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"):
        for groups in RX["ts"].findall(text):
            out += [g for g in groups if g]
    elif ext == ".go":
        out = RX["go_single"].findall(text)
        for block in RX["go_block"].findall(text):
            out += re.findall(r'"([^"]+)"', block)
    return out


def strip_jsonc(text):
    """Remove // and /* */ comments (outside strings) and trailing commas from JSON-with-comments."""
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
            out.append(ch)
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        else:
            out.append(ch)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


class ProjectModel:
    """Contexts, package keys and import resolution for one repository."""

    def __init__(self, root, state):
        self.root = root
        self.state = state or {}
        self.contexts = []
        self.psr4 = self._composer_psr4()
        self.ts_paths = self._ts_paths()
        self.go_module = self._go_module()
        for c in (self.state.get("contexts") or []):
            path = c["path"].strip("/").replace("\\", "/")
            keys = set()
            if c.get("package"):
                keys.add(c["package"].replace("\\", ".").lower())
            derived = self._derive_package(path)
            if derived:
                keys.add(derived.lower())
            public = set(x.lower() for x in (c.get("public") or [])) or DEFAULT_PUBLIC
            self.contexts.append({"name": c["name"], "path": path, "keys": keys, "public": public})
        self.contexts.sort(key=lambda c: -len(c["path"]))
        exempt = ((self.state.get("rules") or {}).get("exempt") or [])
        self.exempt = DEFAULT_EXEMPT + list(exempt)

    def _composer_psr4(self):
        out = []
        for comp in _find_manifests(self.root, ["composer.json"], depth=1):
            data = load_json(comp, {}) or {}
            base = os.path.dirname(rel(self.root, comp)) if rel(self.root, comp) != "composer.json" else ""
            for section in ("autoload", "autoload-dev"):
                for ns, dirs in ((data.get(section) or {}).get("psr-4") or {}).items():
                    for d in (dirs if isinstance(dirs, list) else [dirs]):
                        d = "/".join(x for x in [base, d.strip("/")] if x)
                        out.append((ns.strip("\\"), d))
        return out

    def _ts_paths(self):
        out = []
        for cfg in _find_manifests(self.root, ["tsconfig.json", "jsconfig.json"], depth=1):
            text = strip_jsonc(read_text(cfg))
            try:
                data = json.loads(text)
            except Exception:
                continue
            opts = data.get("compilerOptions") or {}
            base = os.path.normpath(os.path.join(os.path.dirname(cfg), opts.get("baseUrl", ".")))
            for alias, targets in (opts.get("paths") or {}).items():
                if targets:
                    out.append((alias.rstrip("*"), rel(self.root, os.path.join(base, targets[0].rstrip("*")))))
        return out

    def _go_module(self):
        text = read_text(os.path.join(self.root, "go.mod"))
        m = re.search(r"^module\s+(\S+)", text, re.M)
        return m.group(1) if m else None

    def _derive_package(self, path):
        for marker in ("src/main/java/", "src/main/kotlin/", "src/main/scala/"):
            if marker in path + "/":
                return path.split(marker, 1)[1].replace("/", ".")
        for ns, d in sorted(self.psr4, key=lambda x: -len(x[1])):
            d = d.strip("/")
            if path == d or path.startswith(d + "/"):
                restp = path[len(d):].strip("/")
                return ".".join(x for x in [ns.replace("\\", "."), restp.replace("/", ".")] if x)
        if any(path.endswith(e) for e in []):
            return None
        # python: strip a leading src/ (or lib/) folder
        parts = path.split("/")
        if parts and parts[0] in ("src", "lib", "app") and len(parts) > 1:
            parts = parts[1:]
        return ".".join(parts)

    # -- classification
    def context_of_path(self, relpath):
        for c in self.contexts:
            if relpath == c["path"] or relpath.startswith(c["path"] + "/"):
                return c
        return None

    def layer_of_segments(self, segments):
        for s in segments:
            low = s.lower()
            for layer, names in LAYERS.items():
                if low in names:
                    return layer
        return None

    def file_layer(self, relpath):
        ctx = self.context_of_path(relpath)
        sub = relpath[len(ctx["path"]):].strip("/") if ctx else relpath
        segs = sub.split("/")[:-1]
        base = os.path.splitext(sub.split("/")[-1])[0].lower()
        layer = self.layer_of_segments(segs)
        if not layer and base in ("domain", "entities", "models_domain"):
            layer = "domain"
        return ctx, layer

    def is_exempt(self, relpath):
        p = "/" + relpath
        return any(fnmatch.fnmatch(p, "*" + pat if not pat.startswith("*") else pat) for pat in self.exempt)

    def resolve(self, relfile, raw, ext):
        """Return (kind, target) where kind is 'path' (repo-relative), 'dotted' (lowercase) or 'external'."""
        if ext in (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"):
            if raw.startswith("."):
                base = os.path.dirname(relfile)
                return "path", os.path.normpath(os.path.join(base, raw)).replace(os.sep, "/")
            for alias, target in sorted(self.ts_paths, key=lambda x: -len(x[0])):
                if alias and raw.startswith(alias):
                    return "path", os.path.normpath(os.path.join(target, raw[len(alias):])).replace(os.sep, "/")
            return "external", raw
        if ext == ".go":
            if self.go_module and raw.startswith(self.go_module + "/"):
                return "path", raw[len(self.go_module) + 1:]
            return "external", raw
        if ext == ".py" and raw.startswith("."):
            dots = len(raw) - len(raw.lstrip("."))
            pkg = os.path.dirname(relfile).split("/")
            pkg = pkg[: len(pkg) - (dots - 1)] if dots > 1 else pkg
            restp = raw.lstrip(".")
            return "path", "/".join(pkg + ([*restp.split(".")] if restp else []))
        return "dotted", raw.replace("\\", ".").lower()

    def context_of_target(self, kind, target):
        if kind == "path":
            ctx = self.context_of_path(target)
            if ctx:
                return ctx, target[len(ctx["path"]):].strip("/").split("/") if target != ctx["path"] else []
            return None, []
        if kind == "dotted":
            best, best_len = None, -1
            for c in self.contexts:
                for k in c["keys"]:
                    if k and (target == k or target.startswith(k + ".")) and len(k) > best_len:
                        best, best_len = c, len(k)
            if best:
                k = max((k for k in best["keys"] if target == k or target.startswith(k + ".")), key=len)
                restp = target[len(k):].strip(".")
                return best, restp.split(".") if restp else []
        return None, []


def check_file(model, relpath, text=None, state=None, root=None):
    """Architecture rule violations for one file: list of dicts."""
    ext = os.path.splitext(relpath)[1].lower()
    prof_id = cat().ext_profile.get(ext)
    if not prof_id or model.is_exempt(relpath):
        return []
    if text is None:
        text = read_text(os.path.join(model.root, relpath))
    ctx, layer = model.file_layer(relpath)
    forbidden = domain_forbidden(state, root or model.root, prof_id) if layer == "domain" else []
    out = []
    seen = set()
    for raw in parse_imports(text, ext):
        if raw in seen:
            continue
        seen.add(raw)
        kind, target = model.resolve(relpath, raw, ext)
        if layer == "domain":
            cmp_raw = raw.replace("\\", "\\")
            for f in forbidden:
                if cmp_raw == f.rstrip("/\\.") or cmp_raw.startswith(f) or cmp_raw.lower().startswith(f.lower()):
                    out.append({"rule": "domain-purity", "file": relpath, "import": raw,
                                "message": f"domain code imports framework/infrastructure '{raw}'",
                                "fix": "Define a port (interface) in the domain or application layer and implement it in an adapter."})
                    break
        tctx, sub = model.context_of_target(kind, target)
        if not tctx:
            continue
        tlayer = model.layer_of_segments(sub)
        if ctx and tctx["name"] == ctx["name"]:
            if layer == "domain" and tlayer in ("application", "adapters"):
                out.append({"rule": "layer-direction", "file": relpath, "import": raw,
                            "message": f"domain depends on the {tlayer} layer ('{raw}')",
                            "fix": "Dependencies point inwards: move the needed abstraction into the domain, or invert it with a port."})
            elif layer == "application" and tlayer == "adapters":
                out.append({"rule": "layer-direction", "file": relpath, "import": raw,
                            "message": f"application layer depends on an adapter ('{raw}')",
                            "fix": "Depend on a port interface; wire the adapter in the composition root."})
        elif ctx and tctx["name"] != ctx["name"]:
            first = (sub[0].lower() if sub else "")
            if sub and first not in tctx["public"] and not first.startswith("index"):
                out.append({"rule": "context-boundary", "file": relpath, "import": raw,
                            "message": f"context '{ctx['name']}' reaches into internals of '{tctx['name']}' ('{raw}')",
                            "fix": f"Use the public API of '{tctx['name']}' ({', '.join(sorted(tctx['public'])[:4])}) or react to its events."})
    return out


# --------------------------------------------------------------------------------------------- metrics

def walk(root, max_files, deadline):
    n = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d in (".github",)]
        for fn in filenames:
            yield os.path.join(dirpath, fn)
            n += 1
            if n >= max_files or time.time() > deadline:
                return


def compute_metrics(root, state, budget=None):
    c = cat()
    t = thresholds(state)
    started = time.time()
    deadline = started + (budget if budget is not None else float(t.get("scan_budget_seconds", 8)))
    model = ProjectModel(root, state)
    m = {"computed_at": _dt.datetime.now().isoformat(timespec="seconds"), "partial": False,
         "source_files": 0, "loc": 0, "languages": {}, "contexts": {}, "unassigned_loc": 0,
         "big_files": [], "signals": {k: 0 for k in SIGNALS}, "signal_files": {k: [] for k in SIGNALS},
         "compliance_terms": [], "patterns_detected": {}, "violations": [], "violation_counts": {},
         "context_edges": {}, "deployables": [], "git": {}, "functions": 0}
    for ctx in model.contexts:
        m["contexts"][ctx["name"]] = {"loc": 0, "files": 0, "path_exists": os.path.isdir(os.path.join(root, ctx["path"]))}
    comp_found = set()
    pending = dict(c._detect)
    files_seen = 0
    for path in walk(root, int(t.get("max_files", 20000)), deadline):
        files_seen += 1
        r = rel(root, path)
        name = os.path.basename(path)
        ext = os.path.splitext(name)[1].lower()
        is_src = ext in c.ext_profile
        is_aux = (ext in AUX_EXT or name in AUX_NAMES or name.startswith("Dockerfile")) and not is_src
        if not (is_src or is_aux):
            continue
        if name.startswith("Dockerfile") or name in ("serverless.yml", "serverless.yaml"):
            m["deployables"].append(os.path.dirname(r) or ".")
        text = read_text(path, 400_000 if is_src else 200_000)
        if is_aux and len(text) > 199_000:
            continue
        for pid, rxs in list(pending.items()):
            for rx in rxs:
                if rx.search(text):
                    m["patterns_detected"][pid] = r
                    pending.pop(pid, None)
                    break
        if not is_src:
            nf = len(SIGNALS["function_defs"].findall(text))
            if name in ("serverless.yml", "serverless.yaml"):
                nf += len(re.findall(r"(?m)^\s{4}handler:", text))
            m["functions"] = m.get("functions", 0) + nf
            for k in ("broker",):
                if SIGNALS[k].search(text):
                    m["signals"][k] += 1
                    if len(m["signal_files"][k]) < 5:
                        m["signal_files"][k].append(r)
            continue
        if model.is_exempt(r) and re.search(r"(?i)(^|/)(tests?|__tests__)/|\.spec\.|\.test\.|Test\.\w+$|_test\.go$", r):
            continue
        loc = sum(1 for line in text.splitlines() if line.strip())
        m["source_files"] += 1
        m["loc"] += loc
        lang = c.ext_profile[ext]
        m["languages"][lang] = m["languages"].get(lang, 0) + loc
        if loc >= int(t.get("god_file_loc", 1000)):
            m["big_files"].append([r, loc])
        if lang in ("typescript", "python", "java") and SIGNALS["function_defs"].search(text):
            m["functions"] += len(SIGNALS["function_defs"].findall(text))
        for k, rx in SIGNALS.items():
            if rx.search(text):
                m["signals"][k] += 1
                if len(m["signal_files"][k]) < 5:
                    m["signal_files"][k].append(r)
        if m["signals"]["compliance"]:
            for term, rx in COMPLIANCE_WORDS.items():
                if term not in comp_found and re.search(rx, text):
                    comp_found.add(term)
        ctx = model.context_of_path(r)
        if ctx:
            m["contexts"][ctx["name"]]["loc"] += loc
            m["contexts"][ctx["name"]]["files"] += 1
        else:
            m["unassigned_loc"] += loc
        if model.contexts:
            for v in check_file(model, r, text, state, root):
                m["violation_counts"][v["rule"]] = m["violation_counts"].get(v["rule"], 0) + 1
                if len(m["violations"]) < 200:
                    m["violations"].append(v)
            if ctx:
                for raw in parse_imports(text, ext):
                    kind, target = model.resolve(r, raw, ext)
                    tctx, _ = model.context_of_target(kind, target)
                    if tctx and tctx["name"] != ctx["name"]:
                        key = ctx["name"] + "->" + tctx["name"]
                        m["context_edges"][key] = m["context_edges"].get(key, 0) + 1
    if time.time() > deadline:
        m["partial"] = True
    # config-file evidence for architecture tests
    for p in effective_profiles(state, root):
        prof = c.profiles.get(p.get("language")) or {}
        cfg = (prof.get("arch_test") or {}).get("config_file")
        if cfg and "architecture-tests" not in m["patterns_detected"] and glob.glob(os.path.join(root, cfg), recursive=True):
            m["patterns_detected"]["architecture-tests"] = cfg
    m["compliance_terms"] = sorted(comp_found)
    m["big_files"].sort(key=lambda x: -x[1])
    m["big_files"] = m["big_files"][:15]
    m["deployables"] = sorted(set(m["deployables"]))
    m["cycles"] = find_cycles(m["context_edges"])
    m["codeowner_teams"] = codeowner_teams(root)
    m["git"] = git_metrics(root, model, t)
    m["profiles_detected"] = detect_profiles(root)
    m["scan_seconds"] = round(time.time() - started, 2)
    return m


def find_cycles(edges):
    graph = {}
    for k in edges:
        a, b = k.split("->")
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set())
    index, low, stack, onstack, sccs, counter = {}, {}, [], set(), [], [0]

    def strong(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        onstack.add(v)
        for w in graph[v]:
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in onstack:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                onstack.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                sccs.append(sorted(comp))

    for v in list(graph):
        if v not in index:
            strong(v)
    return sccs


def codeowner_teams(root):
    for p in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS", ".gitlab/CODEOWNERS"):
        text = read_text(os.path.join(root, p))
        if text:
            return sorted(set(re.findall(r"@[\w.-]+/[\w.-]+", text)))
    return []


def git_metrics(root, model, t):
    if not os.path.isdir(os.path.join(root, ".git")) and not git(root, "rev-parse", "--git-dir").strip():
        return {"available": False}
    window = int(t.get("git_window_days", 90))
    authors = [a.strip().lower() for a in git(root, "log", f"--since={window}.days", "--format=%aE").splitlines() if a.strip()]
    out = {"available": True, "head": git(root, "rev-parse", "HEAD").strip(),
           "window_days": window, "active_contributors": len(set(authors)), "commits": len(authors)}
    if not model.contexts:
        return out
    cwin = int(t.get("coupling_window_days", 180))
    log = git(root, "log", f"--since={cwin}.days", "--name-only", "--format=@@commit", "-n", "3000", timeout=15)
    per_ctx, pairs = {}, {}
    current = set()

    def flush():
        for a in current:
            per_ctx[a] = per_ctx.get(a, 0) + 1
        cs = sorted(current)
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                k = cs[i] + "+" + cs[j]
                pairs[k] = pairs.get(k, 0) + 1

    for line in log.splitlines():
        if line == "@@commit":
            flush()
            current = set()
        elif line.strip():
            ctx = model.context_of_path(line.strip())
            if ctx:
                current.add(ctx["name"])
    flush()
    coupling = {}
    for k, n in pairs.items():
        a, b = k.split("+")
        denom = min(per_ctx.get(a, 0), per_ctx.get(b, 0)) or 1
        coupling[k] = {"together": n, "ratio": round(n / denom, 2)}
    out["context_commits"] = per_ctx
    out["co_change"] = coupling
    return out


def cached_metrics(root, state, force=False, budget=None):
    cache = os.path.join(root, CACHE_REL, "metrics.json")
    data = load_json(cache)
    t = thresholds(state)
    head = git(root, "rev-parse", "HEAD").strip()
    if data and not force:
        age_h = (time.time() - data.get("ts", 0)) / 3600
        if age_h < float(t.get("cache_hours", 12)) and (data.get("head") == head or age_h < 1) \
                and data.get("state_updated") == (state or {}).get("updated"):
            return data["metrics"]
    m = compute_metrics(root, state, budget)
    try:
        save_json(cache, {"ts": time.time(), "head": head, "state_updated": (state or {}).get("updated"), "metrics": m})
    except Exception:
        pass
    return m


# --------------------------------------------------------------------------------------------- conditions

COND = re.compile(r"^\s*(>=|<=|>|<|==|!=)\s*(.+?)\s*$")


def parse_condition(s):
    s = str(s).strip()
    if s in ("changed", "any"):
        return ("changed", None)
    m = COND.match(s)
    return (m.group(1), m.group(2)) if m else None


def eval_condition(cond, observed, recorded):
    op, raw = cond
    if op == "changed":
        return observed is not None and str(observed) != str(recorded)
    try:
        a, b = float(observed), float(raw)
    except Exception:
        a, b = str(observed).lower(), str(raw).lower()
    return {">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b, "==": a == b, "!=": a != b}[op]


# --------------------------------------------------------------------------------------------- doubts

def observed_drivers(state, m):
    t = thresholds(state)
    obs = {}
    g = m.get("git") or {}
    if g.get("available"):
        obs["active_contributors"] = g.get("active_contributors")
    if m.get("codeowner_teams"):
        obs["teams"] = len(m["codeowner_teams"])
    obs["tenancy"] = "multi" if m["signals"]["tenant"] >= int(t.get("tenant_signal_files", 10)) else None
    obs["messaging"] = True if m["signals"]["broker"] > 0 else None
    obs["deploy_independence"] = True if len(m.get("deployables", [])) >= 2 else None
    obs["deployables"] = len(m.get("deployables", []))
    obs["loc"] = m.get("loc")
    obs["contexts"] = len((state or {}).get("contexts") or [])
    obs["compliance"] = m.get("compliance_terms") or None
    return obs


def compute_doubts(root, state, m):
    if not state:
        return []
    c = cat()
    t = thresholds(state)
    drivers = state.get("drivers") or {}
    decisions = [d for d in (state.get("decisions") or []) if d.get("status", "accepted") == "accepted"]
    obs = observed_drivers(state, m)
    doubts = []

    def related(key):
        return [d["id"] for d in decisions if key in (d.get("assumes") or [])]

    def add(did, driver, assumed, observed, question, decisions_=None, severity="medium"):
        decs = decisions_ if decisions_ is not None else related(driver)
        doubts.append({"id": did, "driver": driver, "assumed": assumed, "observed": observed,
                       "decisions": decs, "question": question, "severity": severity,
                       "action": ("/monch-arch:revisit " + decs[0]) if decs else "/monch-arch:revisit drivers"})

    for key, d in drivers.items():
        recorded = d.get("value")
        ob = obs.get(key)
        cond = parse_condition(d["revisit_if"]) if d.get("revisit_if") else None
        if cond and ob is not None and eval_condition(cond, ob, recorded):
            add(f"driver:{key}", key, recorded, ob,
                f"'{key}' was recorded as {recorded!r} with 'revisit if {d['revisit_if']}'; the repository now shows {ob!r}. "
                f"Do the decisions built on it still hold?", severity="high")
        elif key == "tenancy" and str(recorded).lower() in ("single", "single-tenant", "none") and ob == "multi":
            add("driver:tenancy", key, recorded, "multi (tenant identifiers in %d files)" % m["signals"]["tenant"],
                "Tenancy was recorded as single, but tenant identifiers are spreading through the code. "
                "Is this becoming a multi-tenant product? Isolation (tenant context, row-level security) is much cheaper to add now.",
                severity="high")
        elif key == "messaging" and recorded in (False, "false", "none", "no") and ob:
            add("driver:messaging", key, recorded, "broker/queue usage in %d files" % m["signals"]["broker"],
                "Messaging was recorded as not needed, but queue or broker code appeared. Should events be published reliably (outbox) "
                "and consumed idempotently?")
        elif key == "deploy_independence" and recorded in (False, "false", "no") and ob:
            add("driver:deploy_independence", key, recorded, f"{obs['deployables']} deployables ({', '.join(m['deployables'][:4])})",
                "Independent deployment was recorded as not needed, yet the repository now builds several deployables. "
                "Is the style drifting toward services without a decision?")
        elif key == "compliance" and ob:
            rec = set(x.lower() for x in (recorded if isinstance(recorded, list) else [recorded] if recorded else []))
            new = [x for x in ob if x not in rec]
            if new:
                add("driver:compliance", key, recorded, ob,
                    f"Code mentions {', '.join(new)} but recorded compliance drivers do not. New regulatory requirements usually "
                    "change data handling (audit log, erasure, encryption, residency). Should they be recorded?")
    base = state.get("baseline") or {}
    if base.get("loc") and m.get("loc"):
        f = float(t.get("loc_growth_doubt_factor", 2.0))
        if m["loc"] >= base["loc"] * f and m["loc"] - base["loc"] > 5000:
            add("baseline:loc", "loc", base["loc"], m["loc"],
                f"The codebase grew from {base['loc']} to {m['loc']} lines since the baseline of {base.get('date')}. "
                "Are the context boundaries and the chosen style still the right size?",
                decisions_=[d["id"] for d in decisions if d.get("kind") == "style" or "style" in (d.get("assumes") or [])])
    if base.get("contributors") and obs.get("active_contributors"):
        f = float(t.get("contributors_growth_doubt_factor", 2.0))
        if obs["active_contributors"] >= base["contributors"] * f and obs["active_contributors"] - base["contributors"] >= 3:
            add("baseline:contributors", "active_contributors", base["contributors"], obs["active_contributors"],
                f"Active contributors grew from {base['contributors']} to {obs['active_contributors']}. Team topology drives "
                "architecture (Conway's law): do module ownership and deploy cadence still fit?")
    style = state.get("style")
    nd = len(m.get("deployables", []))
    if style in ("modular-monolith", "layered") and nd >= 3 and "drift:style" not in [x["id"] for x in doubts]:
        add("drift:style", "style", style, f"{nd} deployables",
            f"The recorded style is {style}, but the repository has {nd} deployables. Either record the move to services "
            "(with outbox, tracing and contract tests) or consolidate.",
            decisions_=[d["id"] for d in decisions if "style" in (d.get("assumes") or []) or d.get("kind") == "style"])
    if style == "serverless" and nd >= 3 and not m.get("functions"):
        add("drift:style", "style", style, f"{nd} container deployables, no functions found",
            "The recorded style is serverless, but the repository builds containers and no function definitions were found. Is the decision still current?")
    if style in ("modular-monolith", "layered", "microservices") and m.get("functions", 0) >= 5 and not any(
            "serverless" in (d.get("patterns") or []) for d in decisions):
        add("drift:serverless", "style", style, f"{m['functions']} serverless functions",
            "Serverless functions are multiplying although the recorded style does not include them. Should they be recorded as "
            "part of the architecture (which contexts, which triggers) or folded back into services?", severity="low")
    if style == "microservices" and 0 < nd <= 1 and m.get("source_files", 0) > 50:
        add("drift:style", "style", style, f"{nd} deployable",
            "The recorded style is microservices, but only one deployable exists. Is the decision still current?")
    rec_profiles = {(p.get("language"), tuple(sorted(p.get("frameworks", [])))) for p in (state.get("profile") or [])}
    for p in m.get("profiles_detected", []):
        key = (p["language"], tuple(sorted(p.get("frameworks", []))))
        if rec_profiles and key not in rec_profiles and not any(r[0] == p["language"] and set(p["frameworks"]) <= set(r[1]) for r in rec_profiles):
            add(f"drift:profile:{p['language']}", "profile", [r[0] for r in rec_profiles], p,
                f"A {p['language']} stack ({', '.join(p['frameworks']) or 'no framework'}) appeared that the recorded profile does not cover. "
                "Guardrails and recipes may not apply to it. Update the profile, and decide whether this is a new context or a new service.",
                decisions_=[], severity="low")
    for d in decisions:
        if d.get("review_by") and days_since(d["review_by"]) is not None and days_since(d["review_by"]) >= 0:
            add(f"review:{d['id']}", "review_by", d["review_by"], today(),
                f"{d['id']} ({d.get('title')}) asked to be reviewed by {d['review_by']}.", decisions_=[d["id"]], severity="low")
    ack = state.get("doubts_ack") or {}
    live = []
    for dbt in doubts:
        a = ack.get(dbt["id"])
        if a and (not a.get("until") or (days_since(a["until"]) or 0) < 0) and str(a.get("observed")) == str(dbt["observed"]):
            continue
        live.append(dbt)
    return live


# --------------------------------------------------------------------------------------------- growth advisor

def implemented(state):
    return set((state or {}).get("patterns_implemented", []) or [])


def has_pattern(state, m, pid):
    """True when the pattern is implemented: found in code or confirmed with `arch.py implemented`.
    A declared pattern (intention) is not enough: the advisor warns until it exists in the code."""
    return pid in implemented(state) or pid in (m.get("patterns_detected") or {})


def compute_advice(root, state, m, include_dismissed=False):
    t = thresholds(state)
    recs = []
    style = (state or {}).get("style")
    ctxs = (state or {}).get("contexts") or []
    g = m.get("git") or {}
    contrib = g.get("active_contributors") or 0

    def rec(rid, severity, title, why, evidence, patterns=(), action=None):
        recs.append({"id": rid, "severity": severity, "title": title, "why": why, "evidence": evidence,
                     "patterns": list(patterns), "action": action or (("/monch-arch:add " + patterns[0]) if patterns else "/monch-arch:evolve")})

    if not state:
        if m["source_files"] >= int(t["init_min_source_files"]):
            rec("G01-no-architecture", "medium", "Record the architecture before the codebase decides it for you",
                "There is no recorded architecture. Boundaries, drivers and decisions are implicit and will drift.",
                [f"{m['source_files']} source files, {m['loc']} lines, no .arch/arch.json"], action="/monch-arch:init")
        return recs

    if style in ("layered", None) and (m["loc"] >= t["layered_max_loc"] or len(ctxs) > t["layered_max_contexts"]
                                       or contrib >= t["layered_max_contributors"]):
        rec("G02-outgrow-layered", "high", "Move from layered to a modular monolith",
            "Layered apps stop scaling once several business capabilities and developers share the same layers: every change touches every layer.",
            [f"{m['loc']} lines", f"{len(ctxs)} contexts", f"{contrib} active contributors"],
            ["modular-monolith", "bounded-context", "module-facade", "architecture-tests"], action="/monch-arch:revisit style")
    total = max(m["loc"], 1)
    for name, cm in (m.get("contexts") or {}).items():
        share = cm["loc"] / total
        if cm["loc"] >= t["context_max_loc"] or (len(ctxs) >= 3 and share >= t["context_max_share"]):
            rec(f"G03-large-context:{name}", "medium", f"Context '{name}' is getting too large",
                "A context that holds a large share of the code usually hides several subdomains with different languages and change rates.",
                [f"{cm['loc']} lines ({share:.0%} of the code)"], ["bounded-context", "context-map"],
                action=f"Ask the domain-modeler agent to look for seams in '{name}' (/monch-arch:evolve)")
    vc = m.get("violation_counts") or {}
    nb = vc.get("context-boundary", 0)
    if nb >= t["boundary_violations_warn"]:
        rec("G04-boundary-leaks", "high" if nb >= t["boundary_violations_high"] else "medium",
            "Contexts reach into each other's internals",
            "Imports of another context's internals turn modules into a big ball of mud and block any later extraction.",
            [f"{nb} cross-context internal imports"] + [f"{v['file']} -> {v['import']}" for v in m["violations"] if v["rule"] == "context-boundary"][:3],
            ["module-facade", "domain-events", "anti-corruption-layer"], action="/monch-arch:review")
    nd = vc.get("domain-purity", 0) + vc.get("layer-direction", 0)
    if nd:
        rec("G04b-layer-leaks", "medium", "Domain and application layers depend on frameworks or adapters",
            "Framework types in the domain make business rules hard to test and tie them to infrastructure choices.",
            [f"{nd} layer violations"] + [f"{v['file']}: {v['message']}" for v in m["violations"] if v["rule"] != "context-boundary"][:3],
            ["hexagonal", "adapter"], action="/monch-arch:review")
    for cyc in m.get("cycles", []):
        rec("G05-cycle:" + "-".join(cyc), "high", "Cyclic dependency between contexts: " + " <-> ".join(cyc),
            "Cycles make contexts impossible to change, test or extract independently.",
            [" -> ".join(k for k in m["context_edges"] if k.split("->")[0] in cyc and k.split("->")[1] in cyc)],
            ["domain-events", "module-facade"], action="/monch-arch:evolve")
    for pair, cc in ((g.get("co_change") or {}).items()):
        if cc["together"] >= t["change_coupling_min_commits"] and cc["ratio"] >= t["change_coupling_ratio"]:
            a, b = pair.split("+")
            rec(f"G06-change-coupling:{pair}", "medium", f"'{a}' and '{b}' usually change together",
                "Contexts that change together in most commits probably have a misplaced boundary: merge them or move the shared concept.",
                [f"{cc['together']} commits touch both ({cc['ratio']:.0%} of the smaller context's commits)"],
                ["bounded-context", "context-map"], action="/monch-arch:evolve")
    if len(m.get("big_files", [])) >= t["god_files_warn"]:
        rec("G07-god-files", "low", "Several very large files",
            "Very large classes usually mix several responsibilities and hide aggregates or domain services.",
            [f"{f} ({n} lines)" for f, n in m["big_files"][:5]], ["aggregate", "domain-service"],
            action="Ask Claude to split the largest file along its responsibilities")
    if m["signals"]["broker"] and not has_pattern(state, m, "transactional-outbox"):
        rec("G08-events-without-outbox", "high", "Messages are published without a transactional outbox",
            "Publishing directly after a DB commit loses events on crashes, or publishes events for rolled-back changes.",
            m["signal_files"]["broker"][:3], ["transactional-outbox", "idempotent-consumer", "dead-letter-channel"])
    elif m["signals"]["broker"] and not has_pattern(state, m, "idempotent-consumer"):
        rec("G08b-consumers-not-idempotent", "medium", "Consumers are not idempotent",
            "Every broker delivers at least once; without deduplication, redeliveries repeat side effects.",
            m["signal_files"]["broker"][:3], ["idempotent-consumer"])
    if m["signals"]["http_client"] >= t["http_client_files_warn"] and not has_pattern(state, m, "circuit-breaker"):
        rec("G09-remote-calls-unprotected", "medium", "Remote calls without circuit breakers",
            "One slow dependency can exhaust threads and connections and take the whole application down.",
            [f"HTTP clients in {m['signals']['http_client']} files"] + m["signal_files"]["http_client"][:3],
            ["timeout", "retry", "circuit-breaker", "bulkhead"], action="/monch-arch:add circuit-breaker")
    distributed = (len(m.get("deployables", [])) >= 2 or style in ("microservices", "serverless")
                   or m["signals"]["broker"] > 0 or m.get("functions", 0) >= 2)
    if distributed and not has_pattern(state, m, "distributed-tracing"):
        rec("G10-no-tracing", "medium", "Distributed flows without tracing",
            "With several processes or async steps, logs alone cannot tell where a request failed or slowed down.",
            [f"{len(m.get('deployables', []))} deployables, broker usage in {m['signals']['broker']} files"],
            ["correlation-id", "distributed-tracing"])
    if m["signals"]["tenant"] >= t["tenant_signal_files"] and not has_pattern(state, m, "tenant-context"):
        rec("G11-tenancy-without-isolation", "high", "Tenant data without an isolation model",
            "Tenant ids passed around by hand are one missing WHERE clause away from a data leak.",
            [f"tenant identifiers in {m['signals']['tenant']} files"], ["multi-tenancy", "tenant-context", "row-level-security"])
    if ctxs and not has_pattern(state, m, "architecture-tests"):
        rec("G12-no-architecture-tests", "medium", "Architecture rules are not enforced in CI",
            "The plugin's guardrails only see edits made through Claude; tests catch every change.",
            ["no ArchUnit / import-linter / dependency-cruiser / Deptrac configuration found"], ["architecture-tests"])
    if style == "modular-monolith" and contrib >= t["split_contributors"]:
        for name, n in ((g.get("context_commits") or {}).items()):
            coupled = max([cc["ratio"] for p, cc in (g.get("co_change") or {}).items() if name in p.split("+")] or [0])
            if n >= t["split_min_context_commits"] and coupled <= t["split_max_coupling"]:
                rec(f"G13-extraction-candidate:{name}", "low", f"'{name}' could become a separate service",
                    "It changes often and independently of other contexts, and the team is large enough to own it separately. "
                    "Extract only if independent deployment or scaling is actually needed.",
                    [f"{n} commits in {g.get('window_days')} days", f"max co-change {coupled:.0%}", f"{contrib} contributors"],
                    ["strangler-fig", "database-per-service", "transactional-outbox", "contract-testing"], action=f"/monch-arch:revisit style")
    if style == "microservices" and 0 < contrib <= t["premature_max_contributors"] and len(m.get("deployables", [])) >= t["premature_min_deployables"]:
        rec("G14-premature-distribution", "medium", "More services than the team can comfortably own",
            "A small team running many services pays the full cost of distribution (ops, tracing, sagas) without the organisational benefit.",
            [f"{contrib} contributors, {len(m['deployables'])} deployables"], ["modular-monolith"], action="/monch-arch:revisit style")
    nfun = m.get("functions", 0)
    if nfun and style not in ("serverless",) and nfun >= 3 and not any(d.get("kind") == "style" and "serverless" in (d.get("patterns") or []) for d in state.get("decisions") or []):
        rec("G18-undeclared-serverless", "low", "Serverless functions without a recorded decision",
            "Functions are a deployment style with their own failure, cost and latency profile; record where they fit.",
            [f"{nfun} function definitions found"], ["serverless", "function-per-use-case"], action="/monch-arch:adr")
    if style == "serverless" or nfun >= 3:
        per_ctx = nfun / max(len(ctxs), 1)
        if nfun >= t.get("serverless_functions_sprawl", 50) or (ctxs and per_ctx >= t.get("serverless_functions_per_context", 25)):
            rec("G19-function-sprawl", "medium", "Function sprawl",
                "Many small functions without grouping by bounded context make ownership, deploys and observability hard.",
                [f"{nfun} functions across {len(ctxs) or 'no'} contexts"], ["bounded-context", "function-per-use-case", "distributed-tracing"],
                action="Group functions into one deployable stack per bounded context (/monch-arch:evolve)")
        if m["signals"].get("lambda_invoke"):
            rec("G20-sync-function-chains", "high", "Functions call other functions synchronously",
                "Synchronous function-to-function calls double latency and cost and hide failures; use events, queues or a workflow.",
                m["signal_files"]["lambda_invoke"][:3], ["workflow-orchestration", "publish-subscribe", "storage-first-api"])
        lat = ((state.get("drivers") or {}).get("latency") or {}).get("value")
        if lat not in (None, "", False) and not has_pattern(state, m, "cold-start-mitigation"):
            rec("G21-cold-starts-vs-latency", "medium", "Latency target without cold-start mitigation",
                f"A latency driver is recorded ({lat}) but nothing keeps latency-critical functions warm.",
                [f"latency driver = {lat}"], ["cold-start-mitigation"])
        if not has_pattern(state, m, "least-privilege-iam"):
            rec("G22-shared-iam", "low", "No per-function identities detected",
                "Shared broad roles turn one vulnerable function into access to everything.", [], ["least-privilege-iam"])
    if style == "microservices" or len(m.get("deployables", [])) >= 3:
        if not has_pattern(state, m, "contract-testing"):
            rec("G23-no-contract-tests", "medium", "Independently deployed parts without contract tests",
                "Without consumer-driven contracts, one service's deploy breaks another in production.",
                [f"{len(m.get('deployables', []))} deployables"], ["contract-testing", "api-versioning"])
        if m["signals"]["http_client"] >= t["http_client_files_warn"] and not m["signals"]["broker"]:
            rec("G24-sync-service-chains", "low", "Services talk only synchronously",
                "Long synchronous call chains multiply latency and couple availability; publish events for state changes others react to.",
                [f"HTTP clients in {m['signals']['http_client']} files, no broker usage"], ["publish-subscribe", "transactional-outbox"])
    important = {"event-sourcing", "cqrs", "saga", "multi-tenancy", "microservices", "event-driven", "transactional-outbox", "row-level-security"}
    undeclared = [p for p in (m.get("patterns_detected") or {}) if p in important and p not in declared(state)]
    if undeclared:
        rec("G15-undeclared-patterns", "low", "Patterns in the code that no decision records",
            "Significant patterns without an ADR are surprises for the next developer.",
            [f"{p} (e.g. {m['patterns_detected'][p]})" for p in undeclared], undeclared, action="/monch-arch:adr")
    phase = state.get("phase")
    if phase in ("delivery", "hardening", "release", "evolution"):
        missing = [p for p in declared(state) if cat().patterns.get(p, {}).get("detect") and not has_pattern(state, m, p)]
        if missing:
            rec("G16-declared-not-found", "low", "Declared patterns with no trace in the code",
                "Either they are not implemented yet, or the decision changed without being recorded.",
                missing[:8], missing[:8], action="/monch-arch:review")
    if not (state.get("decisions")):
        rec("G17-no-adrs", "medium", "No architecture decisions recorded",
            "Without ADRs and their assumptions, nobody can tell when a decision has expired.", [], action="/monch-arch:adr")
    if not include_dismissed:
        dismissed = (state.get("advisor") or {}).get("dismissed") or {}
        out = []
        for r in recs:
            until = dismissed.get(r["id"]) or dismissed.get(r["id"].split(":")[0])
            if until and (days_since(until) or 0) < 0:
                continue
            out.append(r)
        recs = out
    order = {"high": 0, "medium": 1, "low": 2}
    recs.sort(key=lambda r: order.get(r["severity"], 3))
    return recs


# --------------------------------------------------------------------------------------------- lifecycle

def conditions(state, m):
    return {
        "always": True,
        "broker": bool(m["signals"]["broker"]) or (((state or {}).get("drivers") or {}).get("messaging", {}).get("value") in (True, "true", "yes")),
        "distributed": len(m.get("deployables", [])) >= 2 or (state or {}).get("style") in ("microservices", "serverless") or m.get("functions", 0) >= 2,
        "http": m["signals"]["http_client"] > 0,
    }


def evaluate_item(root, state, m, phase_id, item, doubts):
    life = lifecycle_state(state) if state else {}
    key = f"{phase_id}.{item['id']}"
    cond = conditions(state, m).get(item.get("when", "always"), True)
    if not cond:
        return "n/a", "not applicable"
    if key in (life.get("done") or []):
        return "done", "marked done"
    ev = item.get("evidence", {})
    det = dict(m.get("patterns_detected") or {})
    for p in implemented(state):
        det.setdefault(p, "confirmed implemented")
    dec = declared(state)
    if "file" in ev:
        for pat in ev["file"]:
            hits = glob.glob(os.path.join(root, pat), recursive=True)
            if hits:
                return "done", rel(root, hits[0])
        return "todo", "no file found"
    if "state" in ev:
        v = (state or {}).get(ev["state"], life.get(ev["state"]))
        return ("done", "recorded") if v else ("todo", "not recorded")
    if "state_min" in ev:
        k, n = ev["state_min"]
        v = (state or {}).get(k) or life.get(k) or []
        return ("done", f"{len(v)} recorded") if len(v) >= n else ("todo", f"{len(v)} recorded, need {n}")
    if "context_paths" in ev:
        ctxs = (state or {}).get("contexts") or []
        missing = [c["name"] for c in ctxs if not os.path.isdir(os.path.join(root, c["path"]))]
        if not ctxs:
            return "todo", "no contexts"
        return ("done", "all paths exist") if not missing else ("todo", "missing: " + ", ".join(missing))
    pats = ev.get("pattern") and [ev["pattern"]] or ev.get("any_pattern") or ev.get("all_patterns")
    if pats:
        need_all = "all_patterns" in ev
        found = [p for p in pats if p in det]
        if (need_all and len(found) == len(pats)) or (not need_all and found):
            return "done", "found in code: " + ", ".join(f"{p} ({det[p]})" for p in found)
        decl = [p for p in pats if p in dec]
        if decl:
            return "partial", "declared but not found in code: " + ", ".join(decl)
        return "todo", "not found"
    if "recent" in ev:
        k, days = ev["recent"]
        d = days_since(life.get(k)) if life.get(k) else None
        return ("done", f"{d} days ago") if d is not None and d <= days else ("todo", "not recently")
    if "no_doubts" in ev:
        return ("done", "no open doubts") if not doubts else ("todo", f"{len(doubts)} open doubts")
    if ev.get("manual"):
        return "todo", f"confirm with: arch.py done {key}"
    return "todo", ""


def compute_next(root, state, m, doubts, recs):
    c = cat()
    phases = c.lifecycle["phases"]
    phase_id = (state or {}).get("phase") or "inception"
    idx = next((i for i, p in enumerate(phases) if p["id"] == phase_id), 0)
    report = {"phase": phase_id, "phase_name": phases[idx]["name"], "goal": phases[idx]["goal"],
              "command": phases[idx].get("command"), "items": [], "carried_over": [], "has_state": bool(state)}
    for i, ph in enumerate(phases[: idx + 1]):
        for item in ph["items"]:
            status, evidence = evaluate_item(root, state, m, ph["id"], item, doubts)
            entry = {"key": f"{ph['id']}.{item['id']}", "title": item["title"], "status": status,
                     "evidence": evidence, "how": item.get("how")}
            if i == idx:
                report["items"].append(entry)
            elif status in ("todo", "partial"):
                report["carried_over"].append(entry)
    applicable = [x for x in report["items"] if x["status"] != "n/a"]
    done = [x for x in applicable if x["status"] == "done"]
    report["progress"] = f"{len(done)}/{len(applicable)}"
    report["ready_to_advance"] = bool(applicable) and len(done) == len(applicable) and idx + 1 < len(phases)
    report["next_phase"] = phases[idx + 1]["id"] if idx + 1 < len(phases) else None
    actions = []
    for d in doubts[:2]:
        actions.append({"kind": "doubt", "text": d["question"], "how": d["action"]})
    for x in report["carried_over"][:2]:
        actions.append({"kind": "carried-over", "text": x["title"], "how": x["how"]})
    for x in [y for y in report["items"] if y["status"] in ("partial", "todo")][:3]:
        actions.append({"kind": "phase", "text": x["title"], "how": x["how"]})
    for r in [r for r in recs if r["severity"] == "high"][:2]:
        actions.append({"kind": "growth", "text": r["title"], "how": r["action"]})
    if report["ready_to_advance"]:
        actions.insert(0, {"kind": "advance", "text": f"All {report['phase_name']} items are done: move to "
                           f"{next(p['name'] for p in phases if p['id'] == report['next_phase'])}",
                           "how": f"arch.py phase {report['next_phase']}"})
    if not state:
        actions = [{"kind": "start", "text": "Record the architecture: drivers, contexts, stack and first decisions", "how": "/monch-arch:init"}]
    report["next_actions"] = actions[:5]
    report["doubts"] = len(doubts)
    report["recommendations"] = len(recs)
    return report


# --------------------------------------------------------------------------------------------- resolver

def resolve_patterns(root, state, ids):
    c = cat()
    unknown = [i for i in ids if i not in c.patterns]
    have = declared(state)
    order, seen = [], set()

    def visit(pid, chain):
        if pid in seen or pid not in c.patterns:
            return
        seen.add(pid)
        for r in c.patterns[pid].get("requires", []):
            visit(r, chain + [pid])
        order.append(pid)

    for i in ids:
        visit(i, [])
    to_add = [p for p in order if p not in have]
    conflicts = []
    native = {}
    for prof, fw in framework_defs(state, root):
        for np_ in fw.get("native_patterns", []):
            native[np_] = fw["name"]
    for p in order:
        for x in c.patterns[p].get("conflicts", []):
            if x in have:
                conflicts.append({"pattern": p, "conflicts_with": x, "source": "declared"})
            elif x in native:
                conflicts.append({"pattern": p, "conflicts_with": x, "source": f"{native[x]} (framework default)"})
    complements = sorted({x for p in order for x in c.patterns[p].get("complements", []) if x not in have and x not in order})
    libs = {}
    for prof, fw in framework_defs(state, root):
        for p in order:
            if p in (fw.get("libraries") or {}):
                libs.setdefault(p, []).append(f"{fw['name']}: {fw['libraries'][p]}")
    recipes = sorted({(cat().profiles.get(pp.get("language")) or {}).get("recipes")
                      for pp in effective_profiles(state, root)} - {None})
    return {"requested": ids, "unknown": unknown, "already_declared": [p for p in order if p in have],
            "to_add": to_add, "conflicts": conflicts, "suggested_complements": complements,
            "owners": {p: c.patterns[p].get("owner_agent") for p in to_add},
            "verification": {p: c.patterns[p].get("verification", []) for p in to_add},
            "references": sorted({c.patterns[p].get("reference") for p in to_add if c.patterns[p].get("reference")}),
            "recipes": recipes, "libraries": libs}


# --------------------------------------------------------------------------------------------- formatting

def fmt_next(rep):
    lines = []
    if not rep["has_state"]:
        lines.append("No architecture recorded yet (.arch/arch.json).")
    lines.append(f"Phase: {rep['phase_name']} ({rep['progress']} done). Goal: {rep['goal']}")
    for x in rep["items"]:
        mark = {"done": "[x]", "partial": "[~]", "todo": "[ ]", "n/a": "[-]"}[x["status"]]
        lines.append(f"  {mark} {x['title']}" + (f"  <- {x['evidence']}" if x["status"] != "todo" or x["evidence"] else ""))
    if rep["carried_over"]:
        lines.append("Unfinished from earlier phases:")
        for x in rep["carried_over"]:
            lines.append(f"  [ ] {x['key']}: {x['title']}")
    lines.append("Next actions:")
    for i, a in enumerate(rep["next_actions"], 1):
        lines.append(f"  {i}. [{a['kind']}] {a['text']}  ->  {a['how']}")
    if rep["doubts"] or rep["recommendations"]:
        lines.append(f"Open doubts: {rep['doubts']}   Growth recommendations: {rep['recommendations']}  (see: arch.py doubts / arch.py advise)")
    return "\n".join(lines)


def fmt_doubts(doubts):
    if not doubts:
        return "No doubts: recorded assumptions still match what the repository shows."
    out = []
    for d in doubts:
        out.append(f"- [{d['severity']}] {d['id']}: {d['question']}\n    assumed: {d['assumed']!r}   observed: {d['observed']!r}"
                   f"\n    affects: {', '.join(d['decisions']) or '(no decision recorded)'}   next: {d['action']}")
    return "\n".join(out)


def fmt_advice(recs):
    if not recs:
        return "No growth recommendations right now."
    out = []
    for r in recs:
        out.append(f"- [{r['severity']}] {r['id']}: {r['title']}\n    why: {r['why']}")
        if r["evidence"]:
            out.append("    evidence: " + "; ".join(str(e) for e in r["evidence"][:4]))
        if r["patterns"]:
            out.append("    patterns: " + ", ".join(r["patterns"]))
        out.append("    next: " + r["action"])
    return "\n".join(out)


def emit(obj, as_json, formatter=None):
    if as_json or formatter is None:
        print(json.dumps(obj, indent=2, ensure_ascii=False))
    else:
        print(formatter(obj))


# --------------------------------------------------------------------------------------------- hooks

def hook_input():
    try:
        data = sys.stdin.read() if not sys.stdin.isatty() else ""
        return json.loads(data) if data.strip() else {}
    except Exception:
        return {}


SESSION_NOTES_REL = os.path.join(CACHE_REL, "session-notes.json")


def session_seen(root, session):
    """Keys of context already injected in this session, so hooks do not repeat themselves."""
    seen = load_json(os.path.join(root, SESSION_NOTES_REL), {}) or {}
    return seen, set(seen.get(session or "default", []))


def session_save(root, session, seen, keys):
    seen.pop(session or "default", None)
    seen[session or "default"] = sorted(keys)
    try:
        save_json(os.path.join(root, SESSION_NOTES_REL), dict(list(seen.items())[-20:]))
    except Exception:
        pass


def hook_session_start(args):
    data = hook_input()
    root = find_root(data.get("cwd") if data.get("cwd") and not os.environ.get("CLAUDE_PROJECT_DIR") else None)
    state = load_state(root)
    if state and data.get("source") == "compact":
        # the summary may have dropped earlier notes: allow hooks to say them again
        seen, _ = session_seen(root, data.get("session_id"))
        if (data.get("session_id") or "default") in seen:
            session_save(root, data.get("session_id"), seen, set())
    if not state:
        if data.get("source") == "compact":
            return 0
        n = 0
        deadline = time.time() + 2
        for p in walk(root, 3000, deadline):
            if os.path.splitext(p)[1].lower() in cat().ext_profile:
                n += 1
        if n >= int(cat().growth.get("init_min_source_files", 30)):
            ctx = ("[monch-arch plugin] This repository has no recorded architecture (.arch/arch.json). When the developer works on "
                   "application design or features, suggest once, in one line, that /monch-arch:init records drivers, bounded contexts and "
                   "a stack so the plugin can guide the project and warn when circumstances change.")
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": ctx}}))
        return 0
    mode = option("advisor", "session")
    m = cached_metrics(root, state, budget=float(thresholds(state).get("scan_budget_seconds", 8)))
    doubts = compute_doubts(root, state, m)
    recs = compute_advice(root, state, m) if mode == "session" else []
    rep = compute_next(root, state, m, doubts, recs)
    lines = [f"[monch-arch plugin] Project '{state['project']['name']}': stack {state.get('stack') or 'custom'} "
             f"({state.get('style')}), phase {rep['phase_name']} {rep['progress']}."]
    if rep["next_actions"]:
        a = rep["next_actions"][0]
        lines.append(f"Next step: {a['text']} ({a['how']}).")
    if doubts:
        lines.append("Open doubts about recorded decisions:")
        for d in doubts[:3]:
            lines.append(f"- {d['question']} (affects {', '.join(d['decisions']) or 'drivers'}; {d['action']})")
    shown = load_json(os.path.join(root, CACHE_REL, "shown.json"), {}) or {}
    fresh = [r for r in recs if r["severity"] in ("high", "medium") and shown.get(r["id"]) != today()
             and (days_since(shown.get(r["id"])) is None or days_since(shown.get(r["id"])) >= 1)]
    if fresh:
        lines.append("Growth advisor:")
        for r in fresh[:3]:
            lines.append(f"- [{r['severity']}] {r['title']} ({r['action']})")
            shown[r["id"]] = today()
        try:
            save_json(os.path.join(root, CACHE_REL, "shown.json"), shown)
        except Exception:
            pass
    lines.append("Guidance for Claude: lead the developer through the current phase. If there are open doubts, raise them briefly "
                 "early in the session, explain what changed and which decision is affected, and offer /monch-arch:revisit; do not "
                 "change the architecture silently. Mention growth recommendations only when relevant to the task.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}))
    return 0


def hook_prompt(args):
    data = hook_input()
    prompt = data.get("prompt") or ""
    root = find_root()
    state = load_state(root)
    if not prompt or prompt.strip().startswith("/monch-arch:"):
        return 0
    if not state:
        if re.search(r"(?i)\b(architecture|microservices?|bounded context|ddd|domain.driven|hexagonal|clean architecture|"
                     r"new (app|application|service|project|product)|enterprise app)", prompt):
            ctx = ("[monch-arch plugin] The developer is talking about architecture or a new application and no architecture is recorded. "
                   "Offer /monch-arch:init once (it interviews for drivers, cuts bounded contexts and picks a stack), then continue with the request.")
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}}))
        return 0
    drivers = state.get("drivers") or {}
    decisions = [d for d in (state.get("decisions") or []) if d.get("status", "accepted") == "accepted"]
    hits = []
    for name, rx, keys in PROMPT_CATEGORIES:
        if re.search(rx, prompt):
            hits.append((name, keys))
    if not hits:
        return 0
    facts = []
    for name, keys in hits[:4]:
        recorded = [(k, drivers[k]) for k in keys if k in drivers]
        if recorded:
            for k, d in recorded:
                decs = [f"{x['id']} ({x.get('title')})" for x in decisions if k in (x.get("assumes") or [])]
                facts.append(f"- {name}: recorded {k} = {d.get('value')!r} on {d.get('recorded', '?')}"
                             + (f", revisit if {d['revisit_if']}" if d.get("revisit_if") else "")
                             + (f"; used by {', '.join(decs)}" if decs else ""))
        elif name == "deployment" and state.get("style"):
            decs = [f"{x['id']} ({x.get('title')})" for x in decisions if x.get("kind") == "style" or "style" in (x.get("assumes") or [])]
            facts.append(f"- deployment: recorded style = {state['style']}" + (f"; decided in {', '.join(decs)}" if decs else ""))
        else:
            facts.append(f"- {name}: no driver recorded for {', '.join(keys)}")
    # Each fact is injected once per session (again only if the recorded state changes); the earlier note stays in context.
    session = data.get("session_id")
    seen, seen_s = session_seen(root, session)
    new = [f for f in facts if "prompt:" + hashlib.sha1(f.encode()).hexdigest()[:12] not in seen_s]
    if not new:
        return 0
    seen_s.update("prompt:" + hashlib.sha1(f.encode()).hexdigest()[:12] for f in new)
    lines = ["[monch-arch plugin] This message may touch recorded architecture drivers."] + new
    if "prompt:guide" in seen_s:
        lines.append("Same rule as before: if this changes a recorded assumption, name the decision and the change, voice the doubt "
                     "and offer /monch-arch:revisit; otherwise ignore this note.")
        session_save(root, session, seen, seen_s)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "\n".join(lines)}}))
        return 0
    seen_s.add("prompt:guide")
    session_save(root, session, seen, seen_s)
    lines.append("If the message changes a recorded assumption (new numbers, new requirement, new constraint), say so explicitly before "
                 "acting: name the decision, the old assumption and the new information, express your doubt about whether the "
                 "decision still holds, and offer /monch-arch:revisit <decision>. If a relevant driver is not recorded, offer to record it. "
                 "If nothing changes, do not mention this note.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "\n".join(lines)}}))
    return 0


def hook_post_edit(args):
    data = hook_input()
    mode = option("guardrails", "block")
    if mode == "off":
        return 0
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("path")
    if not path:
        return 0
    root = find_root()
    state = load_state(root)
    if not state:
        return 0
    abspath = path if os.path.isabs(path) else os.path.join(root, path)
    r = rel(root, abspath)
    if r.startswith(".."):
        return 0
    ext = os.path.splitext(r)[1].lower()
    if ext not in cat().ext_profile:
        return 0
    text = read_text(abspath)
    model = ProjectModel(root, state)
    violations = check_file(model, r, text, state, root) if model.contexts or state.get("style") in ("hexagonal", "clean-architecture") else []
    notes = []
    session = data.get("session_id")
    seen, seen_s = session_seen(root, session)
    before = set(seen_s)
    m_cache = (load_json(os.path.join(root, CACHE_REL, "metrics.json"), {}) or {}).get("metrics") or {"patterns_detected": {}}

    def note_once(key, text_):
        if key not in seen_s:
            seen_s.add(key)
            notes.append(text_)

    drivers = state.get("drivers") or {}
    if SIGNALS["broker"].search(text) and not has_pattern(state, m_cache, "transactional-outbox"):
        note_once("broker", "This file uses a message broker/queue, but no transactional outbox is declared or detected. "
                            "Mention to the developer that events published outside the DB transaction can be lost or duplicated, "
                            "and offer /monch-arch:add transactional-outbox.")
    if SIGNALS["tenant"].search(text) and str((drivers.get("tenancy") or {}).get("value", "")).lower() in ("single", "single-tenant", "none"):
        note_once("tenant", "This file introduces tenant identifiers while the recorded tenancy driver is 'single'. Express this doubt "
                            "to the developer: is the product becoming multi-tenant? If yes, offer /monch-arch:revisit drivers.")
    for term, rx in COMPLIANCE_WORDS.items():
        rec = (drivers.get("compliance") or {}).get("value") or []
        rec = rec if isinstance(rec, list) else [rec]
        if re.search(rx, text) and term not in [str(x).lower() for x in rec]:
            note_once("compliance:" + term, f"This file mentions {term.upper()}, which is not among the recorded compliance drivers. "
                                            "Ask the developer whether it is a new requirement and offer to record it (/monch-arch:revisit drivers).")
    if violations:
        msg = "Architecture guardrail (monch-arch plugin) found violations in " + r + ":\n" + "\n".join(
            f"- [{v['rule']}] {v['message']}. Fix: {v['fix']}" for v in violations[:6])
        if "guardrail-guide" in seen_s:
            msg += "\nFix it as before, or record an agreed exception via an ADR; never silence the rule without asking."
        else:
            seen_s.add("guardrail-guide")
            msg += ("\nRevise the change so it follows the recorded architecture, or, if the developer explicitly wants this exception, "
                    "record it (add a glob to rules.exempt in .arch/arch.json via an ADR). Never silence the rule without asking.")
    if seen_s != before:
        session_save(root, session, seen, seen_s)
    if violations:
        if mode == "block":
            out = {"decision": "block", "reason": msg}
            if notes:
                out["hookSpecificOutput"] = {"hookEventName": "PostToolUse", "additionalContext": "\n".join(notes)}
            print(json.dumps(out))
            return 0
        notes.insert(0, msg)
    if notes:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(notes)}}))
    return 0


# --------------------------------------------------------------------------------------------- CLI commands

def need_state(root):
    st = load_state(root)
    if not st:
        sys.exit("No .arch/arch.json in %s. Run /monch-arch:init (or: arch.py state init --name <project>)." % root)
    return st


def cmd_state(a):
    root = find_root(a.root)
    if a.action == "init":
        if load_state(root) and not a.force:
            sys.exit(".arch/arch.json already exists (use --force to overwrite)")
        st = new_state(root, a.name or os.path.basename(root), a.stack)
        save_state(root, st)
        print(f"Created {STATE_REL} (stack={a.stack}, profile={st['profile']})")
    elif a.action == "show":
        print(json.dumps(need_state(root), indent=2, ensure_ascii=False))
    elif a.action == "validate":
        errors, warnings = validate_state(need_state(root))
        for w in warnings:
            print("warning:", w)
        for e in errors:
            print("error:", e)
        print("valid" if not errors else "invalid")
        return 1 if errors else 0
    elif a.action == "path":
        print(state_path(root))
    return 0


def cmd_detect(a):
    root = find_root(a.root)
    profs = detect_profiles(root)
    out = []
    for p in profs:
        prof = cat().profiles[p["language"]]
        fws = [fw for fw in prof.get("frameworks", []) if fw["id"] in p["frameworks"]]
        out.append({"language": p["language"], "frameworks": p["frameworks"], "layout": prof.get("layout"),
                    "framework_layouts": {fw["id"]: fw.get("layout") for fw in fws},
                    "framework_notes": {fw["id"]: fw.get("notes") for fw in fws},
                    "native_patterns": {fw["id"]: fw.get("native_patterns", []) for fw in fws},
                    "arch_test": prof.get("arch_test"), "test_infra": prof.get("test_infra"),
                    "recipes": os.path.join(PLUGIN_ROOT, "skills", "patterns", prof.get("recipes", ""))})
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_metrics(a):
    root = find_root(a.root)
    st = load_state(root)
    m = cached_metrics(root, st, force=a.fresh, budget=a.budget)
    if a.json:
        print(json.dumps(m, indent=2, ensure_ascii=False))
    else:
        print(f"source files {m['source_files']}, lines {m['loc']}, languages {m['languages']}, partial={m['partial']}")
        for n, cm in m["contexts"].items():
            print(f"  context {n}: {cm['loc']} lines, {cm['files']} files")
        print(f"  deployables: {m['deployables']}  serverless functions: {m.get('functions', 0)}")
        print(f"  signals: {m['signals']}")
        print(f"  patterns detected: {', '.join(sorted(m['patterns_detected']))}")
        print(f"  violations: {m['violation_counts']}  cycles: {m['cycles']}")
        g = m["git"]
        if g.get("available"):
            print(f"  git: {g['active_contributors']} contributors / {g['commits']} commits in {g['window_days']} days")
    return 0


def _all(root, fresh=False):
    st = load_state(root)
    m = cached_metrics(root, st, force=fresh)
    doubts = compute_doubts(root, st, m)
    recs = compute_advice(root, st, m)
    return st, m, doubts, recs


def cmd_next(a):
    root = find_root(a.root)
    st, m, doubts, recs = _all(root, a.fresh)
    emit(compute_next(root, st, m, doubts, recs), a.json, fmt_next)
    return 0


def cmd_doubts(a):
    root = find_root(a.root)
    st, m, doubts, _ = _all(root, a.fresh)
    emit(doubts, a.json, fmt_doubts)
    return 0


def cmd_advise(a):
    root = find_root(a.root)
    st = load_state(root)
    m = cached_metrics(root, st, force=a.fresh)
    recs = compute_advice(root, st, m, include_dismissed=a.all)
    emit(recs, a.json, fmt_advice)
    return 0


def cmd_check(a):
    root = find_root(a.root)
    st = need_state(root)
    model = ProjectModel(root, st)
    files = a.paths
    out = []
    if not files:
        m = compute_metrics(root, st, budget=60)
        out = m["violations"]
    else:
        for f in files:
            out += check_file(model, rel(root, f if os.path.isabs(f) else os.path.join(root, f)), None, st, root)
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        if not out:
            print("No architecture violations.")
        for v in out:
            print(f"- [{v['rule']}] {v['file']}: {v['message']}\n    fix: {v['fix']}")
    return 1 if out and a.strict else 0


def cmd_resolve(a):
    root = find_root(a.root)
    res = resolve_patterns(root, load_state(root), a.ids)
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    if res["unknown"]:
        print("Unknown patterns: " + ", ".join(res["unknown"]) + "  (see: arch.py list)")
    print("Will add (dependency order): " + (", ".join(res["to_add"]) or "nothing new"))
    if res["already_declared"]:
        print("Already declared: " + ", ".join(res["already_declared"]))
    for cf in res["conflicts"]:
        print(f"CONFLICT: {cf['pattern']} conflicts with {cf['conflicts_with']} ({cf['source']})")
    if res["suggested_complements"]:
        print("Often combined with: " + ", ".join(res["suggested_complements"]))
    for p, owner in res["owners"].items():
        print(f"  {p}: owner agent {owner}; verify: " + "; ".join(res["verification"].get(p, [])))
    for p, libs in res["libraries"].items():
        for l in libs:
            print(f"  library for {p}: {l}")
    if res["references"]:
        print("Read: " + ", ".join(os.path.join(PLUGIN_ROOT, "skills", "patterns", r) for r in res["references"]))
    if res["recipes"]:
        print("Recipes: " + ", ".join(os.path.join(PLUGIN_ROOT, "skills", "patterns", r) for r in res["recipes"]))
    return 0


def cmd_show(a):
    root = find_root(a.root)
    p = cat().patterns.get(a.id)
    if not p:
        close = [x for x in cat().patterns if a.id.lower() in x or a.id.lower() in cat().patterns[x]["name"].lower()]
        sys.exit(f"Unknown pattern '{a.id}'. Did you mean: {', '.join(close[:8]) or '(see arch.py list)'}")
    res = dict(p)
    libs = {}
    for prof, fw in framework_defs(load_state(root), root):
        if a.id in (fw.get("libraries") or {}):
            libs[fw["name"]] = fw["libraries"][a.id]
        if a.id in fw.get("native_patterns", []):
            libs[fw["name"] + " (built in)"] = "the framework already applies this pattern by default"
    res["libraries_for_this_project"] = libs
    res.pop("detect", None)  # engine-internal regexes; noise for the reader
    print(json.dumps(res, ensure_ascii=False, separators=(",", ":")))
    return 0


def cmd_list(a):
    c = cat()
    rows = sorted(c.patterns.values(), key=lambda p: (p["category"], p["id"]))
    if a.category:
        rows = [p for p in rows if p["category"] == a.category]
    cur = None
    for p in rows:
        if p["category"] != cur:
            cur = p["category"]
            print(f"\n{cur}")
        print(f"  {p['id']:<26} {p['summary'][:100]}")
    return 0


def cmd_stacks(a):
    c = cat()
    if a.id:
        st = c.stacks.get(a.id.upper())
        if not st:
            sys.exit("Unknown stack. Options: " + ", ".join(c.stacks))
        print(json.dumps(dict(st, patterns=c.stack_patterns(a.id.upper())), ensure_ascii=False, separators=(",", ":")))
        return 0
    for sid, st in c.stacks.items():
        print(f"{sid}  {st['name']}{' (default)' if st.get('default') else ''}\n   style: {st['style']}\n   fits: {st['fits']}")
    return 0


def cmd_phase(a):
    root = find_root(a.root)
    st = need_state(root)
    if a.id not in cat().phase_ids():
        sys.exit("Phases: " + ", ".join(cat().phase_ids()))
    st["phase"] = a.id
    st.setdefault("phase_history", []).append({"phase": a.id, "entered": today(), "note": a.note or ""})
    save_state(root, st)
    print(f"Phase set to {a.id}.")
    return 0


def cmd_done(a, undo=False):
    root = find_root(a.root)
    st = need_state(root)
    life = lifecycle_state(st)
    done = set(life.get("done") or [])
    valid = {f"{p['id']}.{i['id']}" for p in cat().lifecycle["phases"] for i in p["items"]}
    if a.key not in valid:
        sys.exit("Unknown item. Valid: " + ", ".join(sorted(valid)))
    (done.discard if undo else done.add)(a.key)
    life["done"] = sorted(done)
    save_state(root, st)
    print(("Unmarked " if undo else "Marked done: ") + a.key)
    return 0


def cmd_mark(a):
    root = find_root(a.root)
    st = need_state(root)
    life = lifecycle_state(st)
    if a.what == "review":
        life["last_review"] = today()
        life["last_review_clean"] = bool(a.clean)
    elif a.what == "evolve":
        life["last_evolve"] = today()
        st.setdefault("advisor", {})["last_review"] = today()
    save_state(root, st)
    print(f"Recorded {a.what} on {today()}.")
    return 0


def cmd_dismiss(a):
    root = find_root(a.root)
    st = need_state(root)
    until = (_dt.date.today() + _dt.timedelta(days=a.days)).isoformat()
    st.setdefault("advisor", {}).setdefault("dismissed", {})[a.id] = until
    save_state(root, st)
    print(f"Dismissed {a.id} until {until}.")
    return 0


def cmd_ack(a):
    root = find_root(a.root)
    st = need_state(root)
    m = cached_metrics(root, st)
    current = {d["id"]: d for d in compute_doubts(root, st, m)}
    if a.id not in current:
        sys.exit("No open doubt with that id. Open: " + (", ".join(current) or "none"))
    until = (_dt.date.today() + _dt.timedelta(days=a.days)).isoformat() if a.days else None
    st.setdefault("doubts_ack", {})[a.id] = {"observed": str(current[a.id]["observed"]), "until": until,
                                             "note": a.note, "date": today()}
    save_state(root, st)
    print(f"Acknowledged {a.id}" + (f" until {until}" if until else " (reopens if the observation changes)") + ".")
    return 0


def cmd_driver(a):
    root = find_root(a.root)
    st = need_state(root)
    if a.action == "set":
        val = a.value
        try:
            val = json.loads(val)
        except Exception:
            pass
        d = st.setdefault("drivers", {}).get(a.key, {})
        old = d.get("value")
        d.update({"value": val, "recorded": today(), "source": a.source or d.get("source", "developer")})
        if a.revisit_if:
            if not parse_condition(a.revisit_if):
                sys.exit("revisit_if must look like '>= 4', '!= single' or 'changed'")
            d["revisit_if"] = a.revisit_if
        if a.note:
            d["note"] = a.note
        if old is not None and old != val:
            d.setdefault("history", []).append({"value": old, "until": today()})
        st["drivers"][a.key] = d
        affected = [x["id"] for x in st.get("decisions", []) if a.key in (x.get("assumes") or [])]
        save_state(root, st)
        print(f"Driver {a.key} = {val!r}" + (f" (was {old!r})" if old is not None and old != val else ""))
        if affected and old is not None and old != val:
            print("Decisions that assume this driver: " + ", ".join(affected) + " -> re-check them (/monch-arch:revisit).")
    elif a.action == "list":
        for k, d in (st.get("drivers") or {}).items():
            print(f"{k}: {d.get('value')!r}  (recorded {d.get('recorded')}, revisit if {d.get('revisit_if', '-')})")
    return 0


def cmd_decision(a):
    root = find_root(a.root)
    st = need_state(root)
    decs = st.setdefault("decisions", [])
    if a.action == "next-id":
        nums = [int(re.sub(r"\D", "", d["id"]) or 0) for d in decs]
        files = glob.glob(os.path.join(root, "docs", "adr", "[0-9]*.md"))
        nums += [int(re.match(r"(\d+)", os.path.basename(f)).group(1)) for f in files if re.match(r"(\d+)", os.path.basename(f))]
        print(f"ADR-{(max(nums) if nums else 0) + 1:04d}")
    elif a.action == "add":
        if any(d["id"] == a.id for d in decs):
            sys.exit(f"{a.id} already exists")
        decs.append({"id": a.id, "title": a.title, "file": a.file, "status": "accepted", "date": today(),
                     "kind": a.kind, "patterns": [x for x in (a.patterns or "").split(",") if x],
                     "assumes": [x for x in (a.assumes or "").split(",") if x], "review_by": a.review_by})
        for p in [x for x in (a.patterns or "").split(",") if x]:
            if p not in st.setdefault("patterns", []):
                st["patterns"].append(p)
        save_state(root, st)
        print(f"Recorded {a.id}.")
    elif a.action == "supersede":
        a.id = a.id or a.target
        if not a.id or not a.by:
            sys.exit("usage: decision supersede <ADR-old> --by <ADR-new>")
        for d in decs:
            if d["id"] == a.id:
                d["status"] = "superseded"
                d["superseded_by"] = a.by
                d["superseded_on"] = today()
        save_state(root, st)
        print(f"{a.id} superseded by {a.by}.")
    elif a.action == "list":
        for d in decs:
            print(f"{d['id']} [{d.get('status')}] {d['title']}  assumes: {', '.join(d.get('assumes') or []) or '-'}")
    return 0


def cmd_implemented(a):
    root = find_root(a.root)
    st = need_state(root)
    imp = set(st.get("patterns_implemented") or [])
    unknown = [i for i in a.ids if i not in cat().patterns]
    if unknown:
        sys.exit("Unknown patterns: " + ", ".join(unknown))
    (imp.difference_update if a.remove else imp.update)(a.ids)
    st["patterns_implemented"] = sorted(imp)
    for i in a.ids:
        if not a.remove and i not in st.setdefault("patterns", []):
            st["patterns"].append(i)
    save_state(root, st)
    print(("Removed: " if a.remove else "Implemented: ") + ", ".join(a.ids))
    return 0


def cmd_feature(a):
    root = find_root(a.root)
    st = need_state(root)
    st.setdefault("features", []).append({"title": a.title, "date": today(),
                                          "contexts": [x for x in (a.contexts or "").split(",") if x],
                                          "patterns": [x for x in (a.patterns or "").split(",") if x], "doc": a.doc})
    save_state(root, st)
    print("Feature recorded.")
    return 0


def cmd_baseline(a):
    root = find_root(a.root)
    st = need_state(root)
    m = cached_metrics(root, st, force=True, budget=60)
    st["baseline"] = {"date": today(), "loc": m["loc"], "contributors": (m.get("git") or {}).get("active_contributors"),
                      "deployables": len(m.get("deployables", [])), "contexts": len(st.get("contexts") or [])}
    save_state(root, st)
    print("Baseline recorded: " + json.dumps(st["baseline"]))
    return 0


def cmd_doctor(a):
    root = find_root(a.root)
    print(f"python {sys.version.split()[0]} (need 3.9+): {'ok' if sys.version_info >= (3, 9) else 'TOO OLD'}")
    print(f"plugin root: {PLUGIN_ROOT}")
    print(f"catalog: {len(cat().patterns)} patterns, {len(cat().stacks)} stacks, {len(cat().profiles)} profiles")
    print(f"project root: {root}")
    print(f"git: {'yes' if git(root, 'rev-parse', '--git-dir').strip() else 'no'}")
    print(f"detected profiles: {detect_profiles(root)}")
    st = load_state(root)
    if st:
        errors, warnings = validate_state(st)
        print(f"state: {'valid' if not errors else 'INVALID'}; " + "; ".join(errors + warnings))
    else:
        print("state: none (run /monch-arch:init)")
    print(f"guardrails={option('guardrails', 'block')} advisor={option('advisor', 'session')}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="arch.py", description="Enterprise architecture engine for the arch Claude Code plugin")
    ap.add_argument("--root", help="project root (default: CLAUDE_PROJECT_DIR, git top level, or cwd)")
    sub = ap.add_subparsers(dest="cmd")

    def add(name, fn, help_):
        p = sub.add_parser(name, help=help_)
        p.set_defaults(fn=fn)
        p.add_argument("--root", default=argparse.SUPPRESS)
        return p

    p = add("state", cmd_state, "init | show | validate | path")
    p.add_argument("action", choices=["init", "show", "validate", "path"])
    p.add_argument("--name")
    p.add_argument("--stack")
    p.add_argument("--force", action="store_true")
    add("detect", cmd_detect, "detect languages and frameworks")
    for name, fn, h in [("metrics", cmd_metrics, "repository metrics"), ("next", cmd_next, "lifecycle guidance: what to do now"),
                        ("doubts", cmd_doubts, "recorded assumptions that no longer match the repository"),
                        ("advise", cmd_advise, "growth recommendations")]:
        p = add(name, fn, h)
        p.add_argument("--json", action="store_true")
        p.add_argument("--fresh", action="store_true", help="ignore the metrics cache")
        if name == "metrics":
            p.add_argument("--budget", type=float, default=60)
        if name == "advise":
            p.add_argument("--all", action="store_true", help="include dismissed")
    p = add("check", cmd_check, "check files (or the whole repo) against architecture rules")
    p.add_argument("paths", nargs="*")
    p.add_argument("--json", action="store_true")
    p.add_argument("--strict", action="store_true", help="exit 1 on violations (CI)")
    p = add("resolve", cmd_resolve, "dependencies, conflicts and libraries for patterns")
    p.add_argument("ids", nargs="+")
    p.add_argument("--json", action="store_true")
    p = add("show", cmd_show, "pattern details")
    p.add_argument("id")
    p = add("list", cmd_list, "list catalog patterns")
    p.add_argument("--category")
    p = add("stacks", cmd_stacks, "list stacks or show one")
    p.add_argument("id", nargs="?")
    p = add("phase", cmd_phase, "set the lifecycle phase")
    p.add_argument("id")
    p.add_argument("--note")
    p = add("done", lambda a: cmd_done(a), "mark a lifecycle item done (phase.item)")
    p.add_argument("key")
    p = add("undone", lambda a: cmd_done(a, undo=True), "unmark a lifecycle item")
    p.add_argument("key")
    p = add("mark", cmd_mark, "record a review or evolve session")
    p.add_argument("what", choices=["review", "evolve"])
    p.add_argument("--clean", action="store_true", help="review had no high findings")
    p = add("dismiss", cmd_dismiss, "dismiss a growth recommendation for N days")
    p.add_argument("id")
    p.add_argument("--days", type=int, default=90)
    p = add("ack", cmd_ack, "acknowledge a doubt after deciding to keep the decision")
    p.add_argument("id")
    p.add_argument("--note", required=True)
    p.add_argument("--days", type=int, default=0)
    p = add("driver", cmd_driver, "set or list architecture drivers")
    p.add_argument("action", choices=["set", "list"])
    p.add_argument("key", nargs="?")
    p.add_argument("value", nargs="?")
    p.add_argument("--revisit-if", dest="revisit_if")
    p.add_argument("--source")
    p.add_argument("--note")
    p = add("decision", cmd_decision, "next-id | add | supersede | list")
    p.add_argument("action", choices=["next-id", "add", "supersede", "list"])
    p.add_argument("target", nargs="?", help="decision id (for supersede)")
    p.add_argument("--id")
    p.add_argument("--title")
    p.add_argument("--file")
    p.add_argument("--kind", default="decision", help="style | pattern | technology | decision")
    p.add_argument("--patterns")
    p.add_argument("--assumes", help="comma-separated driver keys")
    p.add_argument("--review-by", dest="review_by")
    p.add_argument("--by")
    p = add("implemented", cmd_implemented, "confirm patterns are implemented in the code")
    p.add_argument("ids", nargs="+")
    p.add_argument("--remove", action="store_true")
    p = add("feature", cmd_feature, "record a designed feature")
    p.add_argument("title")
    p.add_argument("--contexts")
    p.add_argument("--patterns")
    p.add_argument("--doc")
    add("baseline", cmd_baseline, "snapshot size/team metrics as the baseline for doubts")
    add("doctor", cmd_doctor, "diagnose the installation")
    for name, fn in [("hook-session-start", hook_session_start), ("hook-post-edit", hook_post_edit), ("hook-prompt", hook_prompt)]:
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    if not getattr(a, "fn", None):
        ap.print_help()
        return 0
    if a.cmd.startswith("hook-"):
        try:
            return a.fn(a) or 0
        except Exception as e:  # hooks must never break a session
            if os.environ.get("ARCH_DEBUG"):
                raise
            sys.stderr.write(f"arch hook error: {e}\n")
            return 0
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
