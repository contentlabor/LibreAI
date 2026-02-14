# AI Control Layer – Backlog (V1)

This backlog defines the implementation order for the AI Control Layer.
Work strictly top-down. Do not skip items.

---

## Phase V1-Lite – Gateway Bootstrap

- [x] FastAPI app bootstrap
- [x] /health endpoint
- [x] /v1/models static endpoint

- [ ] Local docker-compose boot for control-layer
- [ ] /v1/chat/completions non-stream dummy response
- [ ] Model whitelist enforcement (static list)
- [ ] Request validation (minimal OpenAI schema)
- [ ] Error handling (invalid model, invalid request)

---

## Phase V1 – Streaming + Provider

- [ ] SSE streaming support for chat completions
- [ ] OpenAI provider adapter (single model)
- [ ] Provider timeout & error mapping
- [ ] Streaming passthrough (no transformation)

---

## Phase V1 – Persistence & Audit

- [ ] MongoDB connection
- [ ] Audit log collection (append-only)
- [ ] Persist request metadata (model, user, timestamp)
- [ ] Persist response metadata (tokens, duration)

---

## Phase V1 – LibreChat Integration

- [ ] Configure LibreChat OpenAI base URL to gateway
- [ ] Smoke test LibreChat → gateway → provider
- [ ] Validate streaming in LibreChat UI

---

## Out of Scope (V2+)

- Stage engine
- Multi-agent orchestration
- HITL approval workflows
- Tool execution
- RAG redesign
