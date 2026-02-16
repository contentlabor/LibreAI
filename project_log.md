# Project Log

## 2026-02-16 — LibreChat compatibility (/v1/models + whitelist)

- Expanded `ALLOWED_MODELS` in control-layer whitelist to include `gpt-4o-mini`, `gpt-4o`, `gpt-4.1-mini`, `gpt-4.1`, and temporary `gpt-5.2`.
- Added inline note: "Temporary: added for LibreChat compatibility; will tighten later."
- Updated `/v1/models` to OpenAI-compatible list envelope:
  - top-level: `{ "object": "list", "data": [...] }`
  - per model: `id`, `object: "model"`, `owned_by: "openai"`
- Confirmed local curl returns `HTTP/1.1 200 OK` and includes `gpt-5.2` in the `data` array.

## 2026-02-16 — V1-Lite Milestone 2 (SSE passthrough + OpenAI provider)

- Implemented async OpenAI provider with `httpx` for non-stream and stream paths.
- Added SSE passthrough for `/v1/chat/completions` with `stream=true` via `StreamingResponse`.
- Added provider error mapping for auth, rate-limit, upstream 5xx, timeout, and network failures.
- Kept request guardrails + model whitelist checks before provider invocation.
- Updated audit logging to emit one end-of-request event for both streaming and non-streaming calls.
- Added Cloudflare AI Gateway config prep (`USE_CF_AI_GATEWAY`, `CF_GATEWAY_BASE_URL`).
- Updated Docker/env config and README streaming curl example.
