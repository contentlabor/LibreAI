# LibreAI

## Local Dev Quickstart (Control Layer)

### Prerequisites
- Docker Desktop (Windows-compatible)

### Setup
1. Copy `.env.example` to `.env`
2. Start services:

```bash
docker compose up --build
```

Control Layer will be available at `http://localhost:8001`.

### Smoke tests

```bash
curl http://localhost:8001/health
curl http://localhost:8001/v1/models
```

### Chat completion (Milestone 2)

```bash
curl -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4o-mini",
    "messages": [
      {"role": "user", "content": "Say hello in one short sentence."}
    ],
    "stream": false,
    "max_tokens": 120
  }'
```

### Chat completion streaming (SSE passthrough)

```bash
curl -N -X POST http://localhost:8001/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4o-mini",
    "messages": [
      {"role": "user", "content": "Write a short haiku about engineering."}
    ],
    "stream": true,
    "max_tokens": 120
  }'
```

Streaming note:
- SSE is passed through from upstream (`text/event-stream`) without response transformation.

Expected responses:
- `/health` returns `{"status":"ok"}`
- `/v1/models` returns a model list payload

## Dev: install git hooks

Install the versioned pre-commit hook:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_git_hooks.ps1
```

## Verify pre-commit gate

Manual run:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify_precommit.ps1
```

Secrets gate test (`.env` must be blocked):

```powershell
git add .env
git commit -m "test pre-commit"
```

Expected result: commit is blocked with a `FAIL` message from the pre-commit checks.

## AI Context Snapshot

How to regenerate from repo root:

```bash
python scripts/build_ai_context.py
```

What to upload to an AI assistant:
- Always: `docs/_ai_context/L1_architecture_snapshot.md` + `docs/_ai_context/changelog.md`
- Plus selected: `docs/_ai_context/L2_subsystems/*.md`
