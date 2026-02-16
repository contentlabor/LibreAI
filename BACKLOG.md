# AI Control Layer - Backlog

This backlog defines the implementation order for the AI Control Layer.
Work strictly top-down. Do not skip items.

---

## Phase V1-Lite (2-3 weeks) - Gateway + Streaming + Audit + Guardrails

- [x] FastAPI app bootstrap
- [x] /health endpoint
- [x] /v1/models static endpoint

- [ ] Local docker-compose boot for control-layer
- [ ] /v1/chat/completions non-stream dummy response
- [ ] Model whitelist enforcement (static list)
- [ ] Request validation (minimal OpenAI schema)
- [ ] Error handling (invalid model, invalid request)
- [ ] SSE streaming support for chat completions
- [ ] Cost telemetry in audit events (required)
- [ ] Guardrails config (tenant max input tokens / max output tokens)
- [ ] Hard-fail guardrail errors (no silent truncation)
- [ ] LibreChat integration smoke test (gateway works end-to-end)

---

## Phase V1 Full (later)

- [ ] OpenAI provider adapter (single model)
- [ ] Provider timeout & error mapping
- [ ] Streaming passthrough (no transformation)
- [ ] 3 seeded agents (Ops / Delivery / Tech)
- [ ] Mongo SSOT active end-to-end
- [ ] Governance baseline hardening

---

## Out of Scope (V2+)

- Stage engine
- Multi-agent orchestration
- HITL approval workflows
- Tool execution
- RAG redesign
- Recommendation/routing policies (opt-in)
- Batch API support (cost-saving)
