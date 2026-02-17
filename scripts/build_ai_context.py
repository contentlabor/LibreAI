#!/usr/bin/env python3
"""Generate AI context snapshot under docs/_ai_context/."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT_MSG = "Run from repo root: E:\\Own projects\\LibreAI"
MAX_TOTAL_MD = 60_000
MAX_FILE_MD = 12_000


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def safe(root: Path, rel: str) -> Path:
    p = (root / rel).resolve()
    rr = root.resolve()
    if not str(p).startswith(str(rr)):
        raise RuntimeError(f"Outside repo root blocked: {rel}")
    return p


def read_text(root: Path, rel: str) -> str:
    return safe(root, rel).read_text(encoding="utf-8")


def sha256_file(root: Path, rel: str) -> str:
    return hashlib.sha256(safe(root, rel).read_bytes()).hexdigest()


def git(args: list[str], default: str = "unknown") -> str:
    try:
        out = subprocess.check_output(args, stderr=subprocess.DEVNULL, text=True).strip()
        return out or default
    except Exception:
        return default


def uniq(items: list[str]) -> list[str]:
    return sorted(dict.fromkeys(items))


def parse_requirements(txt: str) -> list[str]:
    return uniq([ln.strip() for ln in txt.splitlines() if ln.strip() and not ln.strip().startswith("#")])


def parse_env_keys(txt: str) -> list[str]:
    keys: list[str] = []
    for ln in txt.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or "=" not in ln:
            continue
        keys.append(ln.split("=", 1)[0].strip())
    return uniq(keys)


def parse_compose(txt: str) -> tuple[list[str], list[dict[str, str]]]:
    services: list[str] = []
    images: list[dict[str, str]] = []
    in_services = False
    cur = ""
    for raw in txt.splitlines():
        if re.match(r"^\s*services:\s*$", raw):
            in_services = True
            continue
        if not in_services:
            continue
        if re.match(r"^[^\s#].*:$", raw):
            break
        msvc = re.match(r"^\s{2}([\w.-]+):\s*$", raw)
        if msvc:
            cur = msvc.group(1)
            services.append(cur)
            continue
        mimg = re.match(r"^\s{4}image:\s*['\"]?([^'\"#]+)['\"]?\s*$", raw)
        if mimg and cur:
            images.append({"service": cur, "image": mimg.group(1).strip()})
    return uniq(services), images


def scan_code(py_files: list[Path], root: Path) -> dict:
    endpoints: list[str] = []
    env_keys: list[str] = []
    providers: list[str] = []
    whitelist_models: list[str] = []
    audit_flags: list[str] = []

    re_ep = re.compile(r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"]")
    re_env = re.compile(r"os\.getenv\(\s*['\"]([A-Z0-9_]+)['\"]")
    re_model = re.compile(r"['\"]([a-zA-Z0-9_.-]+)['\"]")

    for f in sorted(py_files):
        rel = f.relative_to(root).as_posix()
        txt = f.read_text(encoding="utf-8")
        for m, p in re_ep.findall(txt):
            endpoints.append(f"{m.upper()} {p}")
        env_keys.extend(re_env.findall(txt))
        if rel.startswith("apps/control_layer/app/providers/"):
            providers.append(Path(rel).name)
        if "ALLOWED_MODELS" in txt or "is_model_allowed" in txt:
            for m in re_model.findall(txt):
                if m.startswith(("gpt-", "claude-", "gemini-", "o1", "o3")):
                    whitelist_models.append(m)
        low = txt.lower()
        if "audit_events" in low:
            audit_flags.append("MongoDB audit_events usage detected")
        if "write_event" in low:
            audit_flags.append("write_event flow detected")

    return {
        "endpoints": uniq(endpoints),
        "env_keys": uniq(env_keys),
        "providers": uniq(providers),
        "whitelist_models": uniq(whitelist_models),
        "audit_flags": uniq(audit_flags),
    }


def status(ok: bool) -> str:
    return "implemented" if ok else "planned (not implemented)"


def bullets(items: list[str]) -> str:
    return "\n".join([f"- {i}" for i in items]) if items else "- none"


def trim_md(txt: str, limit: int) -> str:
    if len(txt) <= limit:
        return txt
    marker = "\n\n> Truncated to budget.\n"
    keep = max(0, limit - len(marker))
    return txt[:keep].rstrip() + marker


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def diff_keys(old: dict, new: dict) -> dict[str, list[str]]:
    ok = set(old.keys())
    nk = set(new.keys())
    return {
        "added": sorted(nk - ok),
        "removed": sorted(ok - nk),
        "changed": sorted([k for k in ok & nk if old[k] != new[k]]),
    }


def diff_list(old: list[str], new: list[str]) -> dict[str, list[str]]:
    os = set(old)
    ns = set(new)
    return {"added": sorted(ns - os), "removed": sorted(os - ns)}


def main() -> int:
    root = Path.cwd().resolve()
    if not (root / "PROJECT_BLUEPRINT.md").exists() or not (root / "apps").exists():
        print(ROOT_MSG, file=sys.stderr)
        return 1

    # Never read .env; only .env.example.
    out = safe(root, "docs/_ai_context")
    l2 = safe(root, "docs/_ai_context/L2_subsystems")
    out.mkdir(parents=True, exist_ok=True)
    l2.mkdir(parents=True, exist_ok=True)

    inputs = ["PROJECT_BLUEPRINT.md", "BACKLOG.md", "docker-compose.yml", ".env.example"]
    adr = safe(root, "ADR")
    for p in sorted(adr.glob("*.md")):
        inputs.append(p.relative_to(root).as_posix())

    req = safe(root, "apps/control_layer/requirements.txt")
    if req.exists():
        inputs.append("apps/control_layer/requirements.txt")

    py_files = sorted(safe(root, "apps/control_layer/app").glob("**/*.py"))
    for p in py_files:
        inputs.append(p.relative_to(root).as_posix())
    inputs = uniq(inputs)

    blueprint = read_text(root, "PROJECT_BLUEPRINT.md")
    backlog = read_text(root, "BACKLOG.md")
    compose_txt = read_text(root, "docker-compose.yml")
    env_ex = read_text(root, ".env.example")
    adr_docs = [(p, read_text(root, p)) for p in inputs if p.startswith("ADR/")]
    req_txt = read_text(root, "apps/control_layer/requirements.txt") if req.exists() else ""

    reqs = parse_requirements(req_txt)
    services, images = parse_compose(compose_txt)
    env_keys = parse_env_keys(env_ex)
    scan = scan_code(py_files, root)

    has_chat = any(ep.endswith("/v1/chat/completions") for ep in scan["endpoints"])
    has_models = any(ep.endswith("/v1/models") for ep in scan["endpoints"])
    has_whitelist = len(scan["whitelist_models"]) > 0
    has_audit = len(scan["audit_flags"]) > 0
    has_librechat = any("librechat" in s.lower() for s in services)

    blockers: list[str] = []
    if not has_librechat:
        blockers.append("No LibreChat service found in docker-compose.yml")
    if not has_models:
        blockers.append("No /v1/models endpoint detected in apps/control_layer/app")

    old_index_path = safe(root, "docs/_ai_context/index.json")
    old_index = load_json(old_index_path)
    old_hashes = old_index.get("input_hashes", {}) if isinstance(old_index, dict) else {}
    old_signals = old_index.get("signals", {}) if isinstance(old_index, dict) else {}

    hashes = {p: sha256_file(root, p) for p in inputs}
    hash_delta = diff_keys(old_hashes, hashes)
    ep_delta = diff_list(old_signals.get("endpoints", []), scan["endpoints"]) if isinstance(old_signals, dict) else {"added": [], "removed": []}
    env_delta = diff_list(old_signals.get("env_keys", []), scan["env_keys"]) if isinstance(old_signals, dict) else {"added": [], "removed": []}
    wl_delta = diff_list(old_signals.get("whitelist_models", []), scan["whitelist_models"]) if isinstance(old_signals, dict) else {"added": [], "removed": []}

    generated_at = now_iso()
    branch = git(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    commit = git(["git", "rev-parse", "HEAD"])

    adr_lines = []
    for rel, txt in adr_docs:
        first = txt.splitlines()[0].lstrip("# ").strip() if txt.splitlines() else "ADR"
        adr_lines.append(f"- `{rel}`: {first}")

    md: dict[str, str] = {}
    md["README.md"] = f"""# AI Context Snapshot

Generated read model for AI assistants from repository SSOT sources.

## Generation
- Script: `scripts/build_ai_context.py`
- Command: `python scripts/build_ai_context.py`
- Generated at: `{generated_at}`

## Content
- L1 architecture snapshot
- L2 subsystem snapshots
- ADR summary
- dependency inventory
- machine index + input hashes
- changelog delta vs previous run

## No secrets policy
- `.env` is never read.
- only `.env.example` is used.
- Output includes key names and architecture facts only.
"""

    md["L1_architecture_snapshot.md"] = f"""# L1 Architecture Snapshot

## Inputs
- `PROJECT_BLUEPRINT.md`
- `BACKLOG.md`
- `ADR/*.md`
- `docker-compose.yml`
- `.env.example`
- `apps/control_layer/app/**`

## Snapshot
- Control layer exposes OpenAI-compatible endpoints.
- Whitelist and provider adapter patterns are present in code.
- Audit write path is present.
- Deployment baseline uses docker compose services.

## Status matrix
- Chat completions endpoint: **STATUS: {status(has_chat)}**
- Models listing endpoint: **STATUS: {status(has_models)}**
- Whitelist enforcement: **STATUS: {status(has_whitelist)}**
- Audit write flow: **STATUS: {status(has_audit)}**
- LibreChat integration in compose: **STATUS: {status(has_librechat)}**

## Evidence
- Endpoints:\n{bullets(scan['endpoints'])}
- Providers:\n{bullets(scan['providers'])}
- Env keys (.env.example + code):\n{bullets(uniq(env_keys + scan['env_keys']))}
"""

    md["L2_subsystems/gateway.md"] = f"""# Gateway

- **STATUS: {status(bool(scan['endpoints']))}**
- OpenAI-compatible API boundary.

## Endpoints
{bullets(scan['endpoints'])}

## Source paths
- `apps/control_layer/app/main.py`
- `apps/control_layer/app/routes/`
"""

    md["L2_subsystems/audit.md"] = f"""# Audit

- **STATUS: {status(has_audit)}**

## Signals
{bullets(scan['audit_flags'])}

## Source paths
- `apps/control_layer/app/services/audit_service.py`
- `apps/control_layer/app/main.py`
"""

    md["L2_subsystems/providers.md"] = f"""# Providers

- **STATUS: {status(bool(scan['providers']))}**

## Provider files
{bullets(scan['providers'])}

## Whitelist models
{bullets(scan['whitelist_models'])}

## Note
- Placeholder adapters are treated as planned unless implemented code is present.
"""

    ckeys = [k for k in scan["env_keys"] if k in ["MAX_INPUT_CHARS", "MAX_OUTPUT_TOKENS", "MAX_MESSAGES"]]
    md["L2_subsystems/cost_guardrails.md"] = f"""# Cost Guardrails

- **STATUS: {status(bool(ckeys))}**

## Detected controls
{bullets(ckeys)}

## Rule
- Items documented only in blueprint/backlog without code evidence remain **STATUS: planned (not implemented)**.
"""

    md["L2_subsystems/deployment.md"] = f"""# Deployment

- **STATUS: {status(bool(services))}**

## Compose services
{bullets(services)}

## Docker images
{bullets([f"{x['service']}: {x['image']}" for x in images])}
"""

    md["L2_subsystems/librechat_integration.md"] = f"""# LibreChat Integration

- **STATUS: {status(has_librechat)}**

## Current status
- Blueprint/backlog describe LibreChat as temporary UI layer.

## Blockers
{bullets(blockers)}
"""

    md["adr_summary.md"] = "# ADR Summary\n\n" + ("\n".join(adr_lines) if adr_lines else "- none") + "\n"

    md["changelog.md"] = f"""# Changelog

Generated at: `{generated_at}`

## Inputs delta (hash-based)
- Added:\n{bullets(hash_delta['added'])}
- Changed:\n{bullets(hash_delta['changed'])}
- Removed:\n{bullets(hash_delta['removed'])}

## Key diffs
- Endpoints added:\n{bullets(ep_delta['added'])}
- Endpoints removed:\n{bullets(ep_delta['removed'])}
- Env keys added:\n{bullets(env_delta['added'])}
- Env keys removed:\n{bullets(env_delta['removed'])}
- Whitelist models added:\n{bullets(wl_delta['added'])}
- Whitelist models removed:\n{bullets(wl_delta['removed'])}
"""

    ordered = [
        "README.md",
        "L1_architecture_snapshot.md",
        "L2_subsystems/gateway.md",
        "L2_subsystems/audit.md",
        "L2_subsystems/providers.md",
        "L2_subsystems/cost_guardrails.md",
        "L2_subsystems/deployment.md",
        "L2_subsystems/librechat_integration.md",
        "adr_summary.md",
        "changelog.md",
    ]

    total = 0
    final_md: dict[str, str] = {}
    for rel in ordered:
        one = trim_md(md[rel], MAX_FILE_MD)
        one = trim_md(one, max(1, MAX_TOTAL_MD - total))
        total += len(one)
        final_md[rel] = one
    if total > MAX_TOTAL_MD:
        raise RuntimeError("Total markdown budget exceeded")

    for rel, txt in final_md.items():
        p = safe(root, f"docs/_ai_context/{rel}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")

    deps = {
        "generated_at": generated_at,
        "python_requirements": reqs,
        "docker_images": images,
    }
    safe(root, "docs/_ai_context/dependencies.json").write_text(json.dumps(deps, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    artifacts = [
        "docs/_ai_context/README.md",
        "docs/_ai_context/L1_architecture_snapshot.md",
        "docs/_ai_context/L2_subsystems/gateway.md",
        "docs/_ai_context/L2_subsystems/audit.md",
        "docs/_ai_context/L2_subsystems/providers.md",
        "docs/_ai_context/L2_subsystems/cost_guardrails.md",
        "docs/_ai_context/L2_subsystems/deployment.md",
        "docs/_ai_context/L2_subsystems/librechat_integration.md",
        "docs/_ai_context/adr_summary.md",
        "docs/_ai_context/dependencies.json",
        "docs/_ai_context/index.json",
        "docs/_ai_context/changelog.md",
    ]
    index = {
        "repo": root.name,
        "branch": branch,
        "commit": commit,
        "generated_at": generated_at,
        "input_hashes": hashes,
        "artifacts": artifacts,
        "signals": {
            "endpoints": scan["endpoints"],
            "env_keys": scan["env_keys"],
            "whitelist_models": scan["whitelist_models"],
            "providers": scan["providers"],
        },
    }
    safe(root, "docs/_ai_context/index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("Generated docs/_ai_context snapshot successfully.")
    print(f"Total markdown chars: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

