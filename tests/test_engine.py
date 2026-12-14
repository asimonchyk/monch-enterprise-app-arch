"""Tests for plugins/arch/scripts/arch.py. Run: python -m pytest tests -q"""
import io
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "plugins", "arch", "scripts", "arch.py")
sys.path.insert(0, os.path.dirname(SCRIPT))
import arch  # noqa: E402


def run(cwd, *args, stdin=None, env=None):
    e = dict(os.environ, CLAUDE_PROJECT_DIR=str(cwd), CLAUDE_PLUGIN_ROOT=os.path.join(ROOT, "plugins", "arch"))
    e.update(env or {})
    out = subprocess.run([sys.executable, SCRIPT, *args], cwd=cwd, input=stdin, capture_output=True, text=True, env=e)
    return out


def write(base, rel, text):
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def git_init(path):
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    subprocess.run(["git", "-c", "user.email=a@b.c", "-c", "user.name=a", "add", "-A"], cwd=path, check=True)
    subprocess.run(["git", "-c", "user.email=a@b.c", "-c", "user.name=a", "commit", "-qm", "init"], cwd=path, check=True)


def set_state(path, **updates):
    p = path / ".arch" / "arch.json"
    st = json.loads(p.read_text())
    st.update(updates)
    p.write_text(json.dumps(st))


@pytest.fixture
def py_repo(tmp_path):
    write(tmp_path, "pyproject.toml", '[project]\ndependencies=["fastapi","sqlalchemy"]\n')
    write(tmp_path, "src/shop/ordering/domain/order.py", "from sqlalchemy import Column\nfrom shop.billing.domain.invoice import Invoice\n")
    write(tmp_path, "src/shop/ordering/application/place.py", "from shop.billing.public import BillingFacade\nfrom shop.ordering.adapters.db import S\n")
    write(tmp_path, "src/shop/ordering/adapters/db.py", "S = 1\n")
    write(tmp_path, "src/shop/billing/domain/invoice.py", "class Invoice: pass\n")
    write(tmp_path, "src/shop/billing/public/__init__.py", "class BillingFacade: pass\n")
    git_init(tmp_path)
    assert run(tmp_path, "state", "init", "--name", "shop", "--stack", "B").returncode == 0
    set_state(tmp_path, contexts=[{"name": "ordering", "path": "src/shop/ordering"}, {"name": "billing", "path": "src/shop/billing"}],
              drivers={"tenancy": {"value": "single"}, "messaging": {"value": False},
                       "active_contributors": {"value": 1, "revisit_if": ">= 1"}},
              decisions=[{"id": "ADR-0001", "title": "Modular monolith", "kind": "style",
                          "assumes": ["tenancy", "messaging", "active_contributors"], "status": "accepted"}])
    return tmp_path


def test_catalog_loads():
    c = arch.cat()
    assert len(c.patterns) >= 100
    assert {"A", "B", "C", "S"} <= set(c.stacks)
    assert {"python", "typescript", "php", "aws", "gcp"} <= set(c.profiles)
    for sid in c.stacks:
        for p in c.stack_patterns(sid):
            assert p in c.patterns, (sid, p)


def test_detect_python_fastapi(py_repo):
    profs = json.loads(run(py_repo, "detect").stdout)
    assert profs[0]["language"] == "python" and "fastapi" in profs[0]["frameworks"]


def test_python_rules(py_repo):
    out = json.loads(run(py_repo, "check", "--json").stdout)
    rules = {(v["rule"], v["file"]) for v in out}
    assert ("domain-purity", "src/shop/ordering/domain/order.py") in rules
    assert ("context-boundary", "src/shop/ordering/domain/order.py") in rules
    assert ("layer-direction", "src/shop/ordering/application/place.py") in rules
    # public package import is allowed
    assert not any(v["import"] == "shop.billing.public" for v in out)


def test_doubts_and_ack(py_repo):
    doubts = json.loads(run(py_repo, "doubts", "--json", "--fresh").stdout)
    ids = {d["id"] for d in doubts}
    assert "driver:active_contributors" in ids
    assert all(d["decisions"] == ["ADR-0001"] for d in doubts if d["id"] == "driver:active_contributors")
    assert run(py_repo, "ack", "driver:active_contributors", "--note", "still one dev").returncode == 0
    doubts = json.loads(run(py_repo, "doubts", "--json").stdout)
    assert "driver:active_contributors" not in {d["id"] for d in doubts}


def test_messaging_doubt_appears_when_broker_used(py_repo):
    write(py_repo, "src/shop/ordering/adapters/bus.py", "from kafka import KafkaProducer\n")
    doubts = json.loads(run(py_repo, "doubts", "--json", "--fresh").stdout)
    assert "driver:messaging" in {d["id"] for d in doubts}
    recs = json.loads(run(py_repo, "advise", "--json").stdout)
    assert "G08-events-without-outbox" in {r["id"] for r in recs}


def test_next_inception(py_repo):
    rep = json.loads(run(py_repo, "next", "--json").stdout)
    assert rep["phase"] == "inception"
    assert rep["next_actions"]


def test_resolve_requires_and_conflicts(tmp_path):
    write(tmp_path, "composer.json", '{"require":{"laravel/framework":"^11"},"autoload":{"psr-4":{"App\\\\":"src/"}}}')
    res = json.loads(run(tmp_path, "resolve", "saga", "domain-model", "--json").stdout)
    assert res["to_add"].index("transactional-outbox") < res["to_add"].index("saga")
    assert "idempotent-consumer" in res["to_add"]
    assert any(c["conflicts_with"] == "active-record" and "Laravel" in c["source"] for c in res["conflicts"])
    assert "transactional-outbox" in res["libraries"]


def test_php_namespaces(tmp_path):
    write(tmp_path, "composer.json", '{"require":{"symfony/framework-bundle":"7"},"autoload":{"psr-4":{"App\\\\":"src/"}}}')
    write(tmp_path, "src/Ordering/Domain/Order.php",
          "<?php\nuse Symfony\\Component\\HttpFoundation\\Request;\nuse App\\Billing\\Domain\\Invoice;\nuse App\\Billing\\Contracts\\BillingApi;\n")
    write(tmp_path, "src/Billing/Domain/Invoice.php", "<?php\n")
    run(tmp_path, "state", "init", "--name", "x", "--stack", "B")
    set_state(tmp_path, contexts=[{"name": "ordering", "path": "src/Ordering"}, {"name": "billing", "path": "src/Billing"}])
    out = json.loads(run(tmp_path, "check", "--json").stdout)
    imports = {(v["rule"], v["import"]) for v in out}
    assert ("domain-purity", "Symfony\\Component\\HttpFoundation\\Request") in imports
    assert ("context-boundary", "App\\Billing\\Domain\\Invoice") in imports
    assert not any(i == "App\\Billing\\Contracts\\BillingApi" for _, i in imports)


def test_typescript_alias_and_index(tmp_path):
    write(tmp_path, "package.json", '{"dependencies":{"@nestjs/core":"10"}}')
    write(tmp_path, "tsconfig.json", '{ // comment\n "compilerOptions": {"baseUrl": ".", "paths": {"@modules/*": ["src/modules/*"]},}}')
    write(tmp_path, "src/modules/ordering/domain/order.ts",
          "import { Injectable } from '@nestjs/common';\nimport { Invoice } from '@modules/billing/domain/invoice';\nimport { Billing } from '../../billing';\n")
    write(tmp_path, "src/modules/billing/index.ts", "export const x = 1;\n")
    run(tmp_path, "state", "init", "--name", "t", "--stack", "B")
    set_state(tmp_path, contexts=[{"name": "ordering", "path": "src/modules/ordering"}, {"name": "billing", "path": "src/modules/billing"}])
    out = json.loads(run(tmp_path, "check", "--json").stdout)
    rules = {(v["rule"], v["import"]) for v in out}
    assert ("domain-purity", "@nestjs/common") in rules
    assert ("context-boundary", "@modules/billing/domain/invoice") in rules
    assert not any(i == "../../billing" for _, i in rules)


def test_aws_serverless_detection(tmp_path):
    write(tmp_path, "serverless.yml", "service: x\nprovider:\n  name: aws\nfunctions:\n  a:\n    handler: a.h\n  b:\n    handler: b.h\n  c:\n    handler: c.h\n")
    write(tmp_path, "src/a.ts", "import { LambdaClient, InvokeCommand } from '@aws-sdk/client-lambda';\n")
    profs = json.loads(run(tmp_path, "detect").stdout)
    assert any(p["language"] == "aws" for p in profs)
    run(tmp_path, "state", "init", "--name", "s", "--stack", "S")
    m = json.loads(run(tmp_path, "metrics", "--json", "--fresh").stdout)
    assert m["functions"] >= 3
    recs = {r["id"] for r in json.loads(run(tmp_path, "advise", "--json").stdout)}
    assert "G20-sync-function-chains" in recs


def test_gcp_detection(tmp_path):
    write(tmp_path, "main.tf", 'provider "google" {}\nresource "google_cloud_run_v2_service" "x" {}\n')
    profs = json.loads(run(tmp_path, "detect").stdout)
    gcp = [p for p in profs if p["language"] == "gcp"]
    assert gcp and "cloud-run" in gcp[0]["frameworks"]


def test_hook_post_edit_blocks(py_repo):
    payload = json.dumps({"session_id": "s", "tool_input": {"file_path": str(py_repo / "src/shop/ordering/domain/order.py")}})
    out = run(py_repo, "hook-post-edit", stdin=payload)
    data = json.loads(out.stdout)
    assert data["decision"] == "block" and "domain-purity" in data["reason"]
    out = run(py_repo, "hook-post-edit", stdin=payload, env={"CLAUDE_PLUGIN_OPTION_GUARDRAILS": "warn"})
    assert "additionalContext" in json.loads(out.stdout)["hookSpecificOutput"]
    out = run(py_repo, "hook-post-edit", stdin=payload, env={"CLAUDE_PLUGIN_OPTION_GUARDRAILS": "off"})
    assert out.stdout.strip() == ""


def test_hook_post_edit_tenant_doubt(py_repo):
    write(py_repo, "src/shop/ordering/application/tenant.py", "tenant_id = ctx.tenant_id\n")
    payload = json.dumps({"session_id": "s2", "tool_input": {"file_path": str(py_repo / "src/shop/ordering/application/tenant.py")}})
    data = json.loads(run(py_repo, "hook-post-edit", stdin=payload).stdout)
    assert "tenancy" in data["hookSpecificOutput"]["additionalContext"]
    # second time in the same session: no repeat
    assert run(py_repo, "hook-post-edit", stdin=payload).stdout.strip() == ""


def test_hook_prompt_detects_changed_circumstances(py_repo):
    payload = json.dumps({"prompt": "Three new customers will share one instance from next month"})
    data = json.loads(run(py_repo, "hook-prompt", stdin=payload).stdout)
    ctx = data["hookSpecificOutput"]["additionalContext"]
    assert "tenancy" in ctx and "ADR-0001" in ctx
    assert run(py_repo, "hook-prompt", stdin=json.dumps({"prompt": "rename this variable"})).stdout.strip() == ""


def test_hook_session_start(py_repo):
    data = json.loads(run(py_repo, "hook-session-start", stdin="{}").stdout)
    ctx = data["hookSpecificOutput"]["additionalContext"]
    assert "phase" in ctx.lower() and "shop" in ctx


def test_hooks_never_crash(tmp_path):
    out = run(tmp_path, "hook-post-edit", stdin="not json")
    assert out.returncode == 0
    out = run(tmp_path, "hook-session-start", stdin="")
    assert out.returncode == 0


def test_driver_set_and_decision_flow(py_repo):
    out = run(py_repo, "driver", "set", "tenancy", "multi", "--revisit-if", "changed")
    assert "ADR-0001" in out.stdout
    assert run(py_repo, "decision", "next-id").stdout.strip() == "ADR-0002"
    run(py_repo, "decision", "add", "--id", "ADR-0002", "--title", "Pool tenancy", "--assumes", "tenancy", "--patterns", "multi-tenancy")
    run(py_repo, "decision", "supersede", "ADR-0001", "--by", "ADR-0002")
    st = json.loads((py_repo / ".arch/arch.json").read_text())
    assert st["decisions"][0]["status"] == "superseded" and "multi-tenancy" in st["patterns"]
    assert run(py_repo, "state", "validate").returncode == 0


def test_lifecycle_done_and_phase(py_repo):
    assert run(py_repo, "done", "foundation.skeleton").returncode == 0
    assert run(py_repo, "phase", "foundation").returncode == 0
    rep = json.loads(run(py_repo, "next", "--json").stdout)
    assert rep["phase"] == "foundation"
    assert any(i["key"] == "foundation.skeleton" and i["status"] == "done" for i in rep["items"])


def test_hook_prompt_does_not_repeat_within_session(py_repo):
    payload = json.dumps({"session_id": "p1", "prompt": "Three new customers will share one instance"})
    first = json.loads(run(py_repo, "hook-prompt", stdin=payload).stdout)["hookSpecificOutput"]["additionalContext"]
    assert "revisit" in first and "tenancy" in first
    assert run(py_repo, "hook-prompt", stdin=payload).stdout.strip() == ""
    # a new topic in the same session: only the new fact, with the short reminder
    again = json.dumps({"session_id": "p1", "prompt": "We expect 5000 rps at peak"})
    ctx = json.loads(run(py_repo, "hook-prompt", stdin=again).stdout)["hookSpecificOutput"]["additionalContext"]
    assert "scale" in ctx and "tenancy" not in ctx and "Same rule as before" in ctx
    # another session gets the full note
    other = json.dumps({"session_id": "p2", "prompt": "Three new customers will share one instance"})
    assert "tenancy" in run(py_repo, "hook-prompt", stdin=other).stdout
    # after compaction the notes may be gone from context, so they come back
    run(py_repo, "hook-session-start", stdin=json.dumps({"session_id": "p1", "source": "compact"}))
    assert "tenancy" in run(py_repo, "hook-prompt", stdin=payload).stdout


def test_hook_post_edit_guide_shortens(py_repo):
    payload = json.dumps({"session_id": "g1", "tool_input": {"file_path": str(py_repo / "src/shop/ordering/domain/order.py")}})
    first = json.loads(run(py_repo, "hook-post-edit", stdin=payload).stdout)["reason"]
    second = json.loads(run(py_repo, "hook-post-edit", stdin=payload).stdout)["reason"]
    assert "domain-purity" in first and "domain-purity" in second
    assert "rules.exempt" in first and "rules.exempt" not in second and len(second) < len(first)
