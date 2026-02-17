# L1 Architecture Snapshot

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
- Chat completions endpoint: **STATUS: implemented**
- Models listing endpoint: **STATUS: implemented**
- Whitelist enforcement: **STATUS: implemented**
- Audit write flow: **STATUS: implemented**
- LibreChat integration in compose: **STATUS: planned (not implemented)**

## Evidence
- Endpoints:
- GET /health
- GET /v1/models
- POST /v1/chat/completions
- Providers:
- anthropic_provider.py
- gemini_provider.py
- openai_provider.py
- Env keys (.env.example + code):
- CF_GATEWAY_BASE_URL
- CONTROL_LAYER_PORT
- MAX_INPUT_CHARS
- MAX_MESSAGES
- MAX_OUTPUT_TOKENS
- MONGO_DB_NAME
- MONGO_URI
- OPENAI_API_KEY
- OPENAI_BASE_URL
- USE_CF_AI_GATEWAY
