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

Expected responses:
- `/health` returns `{"status":"ok"}`
- `/v1/models` returns a model list payload
