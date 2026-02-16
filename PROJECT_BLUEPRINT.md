AI Control Layer
Final Blueprint & Project Instruction

1. PROJECT OVERVIEW
1.1 Objective
Build a UI-agnostic AI Control Layer that:
* Enforces strict model whitelist (OpenAI / Anthropic / Gemini)
* Owns and governs all memory (SSOT)
* Provides OpenAI-compatible API
* Is audit-ready and AI Act-aware
* Can replace LibreChat UI later without architectural rewrite
LibreChat is currently used only as a temporary interaction layer.

2. ARCHITECTURE
2.1 Logical Architecture
[ UI Layer ]
    LibreChat (temporary)
    Future Custom UI

        ?

[ Proxy Gateway Layer ]
    OpenAI-compatible API
    Model whitelist enforcement
    Request validation
    SSE streaming support

        ?

[ Control Layer (Brain) ]
    Policy Engine
    Provider Router
    Audit Logger
    Agent Runtime
    Memory Service
    (V2: Stage Engine)

        ?

[ MongoDB SSOT ]
    ai_control_layer database

3. SYSTEM COMPONENTS
3.1 UI Layer
Current:
* LibreChat
* Handles OAuth and chat UX
* NOT authoritative
* NOT memory owner
Future:
* Custom UI
* Will connect to the same Control Layer API

3.2 Proxy Gateway
Implemented inside Control Layer (FastAPI).
Responsibilities:
* OpenAI-compatible endpoints
* Model whitelist enforcement
* Streaming (SSE)
* Request validation
* Provider routing
* Audit logging trigger

3.3 Control Layer Modules
* policy_engine
* provider_router
* audit_service
* agent_registry
* memory_service
* thread_service
* (V2) stage_engine

3.4 Database (MongoDB)
Database name:
ai_control_layer
Collections:
* users
* agents
* threads
* messages
* memory_items
* audit_events
* policies
* (V2) runs
* (V2) stages
LibreChat MongoDB remains untouched.

4. INTEGRATION STRATEGY
4.1 LibreChat Integration
LibreChat will:
* Use Control Layer as OpenAI base URL
* Not store provider API keys
* Not be used as SSOT
* Not perform policy logic
Network policy:
LibreChat must NOT be able to access model providers directly.

5. TECHNOLOGY STACK
Language
Python 3.12
API Framework
FastAPI
Runtime
Uvicorn
Database
MongoDB
HTTP Client
httpx (async)
Deployment
Docker Compose
Infrastructure
Hetzner Cloud VPS + Coolify (V1)
Reverse Proxy
Traefik (Coolify-managed)

5.1 Infrastructure & Deployment Principles (V1)
* Tenant-per-VPS isolation model (dedicated instance per customer)
* Single-admin model in V1 (multi-user introduced later)
* Cloudflare sits in front of public ingress
* Cloudflare AI Gateway is enabled in V1 (can be optional during early bootstrap)
* Every model request includes tenant metadata tags (`tenant_id`, `instance_id`) for observability and billing traceability
* Enterprise option (future): dedicated Cloudflare AI Gateway per tenant

5.2 Business / Pricing Guardrails (Doc-level)
* 14-day trial, no credit card
* Self-hosted license option (enterprise entry)
* SaaS tiers: €199 / €599 / €1,499
* Cost optimization is a first-class product and architecture constraint

6. PHASED IMPLEMENTATION

PHASE 1 - V1-Lite (2-3 weeks)
Scope
* OpenAI-compatible /v1/chat/completions
* /v1/models
* Streaming (SSE)
* Model whitelist enforcement
* Minimal audit logging
* LibreChat routed through gateway
* Cost guardrails enabled by default (hard fail):
  * max input tokens (tenant config)
  * max output tokens (tenant config)
* Cost telemetry recorded for every request (token estimates in audit events)
Not Included
* Recommendations and routing policies (opt-in, V2)
* Batch API support (V2.5+)
* Stage engine
* External connectors
* Multi-pass QA
* Advanced governance

PHASE 2 - V1 Full (later)
* 3 seeded agents (Ops / Delivery / Tech)
* MongoDB SSOT active end-to-end
* Governance baseline hardening

PHASE 3 - V2 Governance + HITL
* Risk classification
* HITL approval endpoint
* Policy versioning
* Expanded audit trail
* Recommendations + routing policies (opt-in)

PHASE 4 - V2.5+ Efficiency
* Batch API support (cost-saving)

PHASE 5 - Stage Engine
* Runs / stages state machine
* Agent-driven workflows
* Tool adapters
* Multi-model QA orchestration
* Structured automation

7. AGENT DEFINITIONS
Initial agents:
* Ops
* Delivery
* Tech
Each agent must include:
* agent_key
* system_prompt
* allowed_models
* risk_profile
* version
* is_active
Agents are stored in SSOT, not LibreChat.

8. STREAMING REQUIREMENT
* SSE pass-through
* text/event-stream
* Traefik streaming-compatible proxy path (Coolify-managed)
* No response transformation in V1
Streaming is mandatory for compatibility.

8.1 Cost-First Execution Rules
* V1-Lite enforces tenant-level max input/output token limits
* Guardrail violations are hard-fail errors (no silent truncation)
* Every request emits cost telemetry (estimated tokens/cost context) into audit events

9. GOVERNANCE PRINCIPLES
* All model calls audited
* Append-only audit log
* Model whitelist strictly enforced
* Policy versioned
* SSOT separated from UI
* No direct provider calls from UI

10. DEVELOPMENT ENVIRONMENT
Local
* VS Code
* Roo Code (AI-assisted)
* Docker
* Local Mongo (dev only)
Run:
docker compose up --build

Production (Hetzner + Coolify)
Deployment flow:
git pull
docker compose -f docker-compose.prod.yml up -d --build
No manual code editing on server.

11. MEMORY DESIGN ROADMAP
* Raw messages retained with TTL 30 days
* Snapshots retained with TTL 90 days
* Snapshot generation is token-threshold based (cost-first behavior)
* Long-term memory is explicit only: "Save to memory" action (no auto-extract by default)
* Export artifacts target object storage through adapter pattern; preferred provider: Cloudflare R2 (future)

12. SECRET MANAGEMENT
* API keys stored in:
o local .env
o Coolify-managed env vars
* Never committed
* Never placed inside LibreChat

13. BRANCH STRATEGY
* main ? production
* dev ? integration
* feature/* ? development
Deploy only from main.

14. DEFINITION OF DONE (V1-Lite)
* LibreChat routes through gateway
* Whitelist enforced
* Streaming functional
* Audit event recorded per call
* Cost guardrails active (hard fail)
* Cost telemetry logged per request

15. DEFINITION OF DONE (V1 Full)
* Agents seeded
* Mongo SSOT active

16. NON-GOALS
* LibreChat fork
* LibreChat Mongo manipulation as truth
* Prompt-only control system
* Vendor-locked architecture

17. CORE PRINCIPLE
The AI Control Layer is:
* The system of record
* The policy enforcement engine
* The orchestration core
* The audit authority
UI is replaceable.
Memory is company-owned.
Models are controlled.
Execution is governed.

