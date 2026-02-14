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
DigitalOcean single droplet (V1)

6. PHASED IMPLEMENTATION

PHASE 1 — Gateway + SSOT (V1)
Scope
* OpenAI-compatible /v1/chat/completions
* /v1/models
* Streaming (SSE)
* Model whitelist enforcement
* Minimal audit logging
* 3 seeded agents (Ops / Delivery / Tech)
* MongoDB SSOT
* LibreChat routed through gateway
Not Included
* Stage engine
* External connectors
* Multi-pass QA
* Advanced governance

PHASE 2 — Governance + HITL
* Risk classification
* HITL approval endpoint
* Policy versioning
* Expanded audit trail

PHASE 3 — Stage Engine (V2)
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
* Nginx proxy buffering disabled
* No response transformation in V1
Streaming is mandatory for compatibility.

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

Production (DO)
Deployment flow:
git pull
docker compose -f docker-compose.prod.yml up -d --build
No manual code editing on server.

11. SECRET MANAGEMENT
* API keys stored in:
o local .env
o DO .env
* Never committed
* Never placed inside LibreChat

12. BRANCH STRATEGY
* main ? production
* dev ? integration
* feature/* ? development
Deploy only from main.

13. DEFINITION OF DONE (V1)
* LibreChat routes through gateway
* Whitelist enforced
* Streaming functional
* Audit event recorded per call
* Agents seeded
* Mongo SSOT active

14. NON-GOALS
* LibreChat fork
* LibreChat Mongo manipulation as truth
* Prompt-only control system
* Vendor-locked architecture

15. CORE PRINCIPLE
The AI Control Layer is:
* The system of record
* The policy enforcement engine
* The orchestration core
* The audit authority
UI is replaceable.
Memory is company-owned.
Models are controlled.
Execution is governed.

