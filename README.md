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

### Chat completion (Milestone 1)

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

Milestone 1 note:
- `stream=true` returns `400` (streaming will be implemented in Milestone 2)

Expected responses:
- `/health` returns `{"status":"ok"}`
- `/v1/models` returns a model list payload
