# ADR-0001: Control Layer Boundary and Deployment Model

## Status
Accepted

## Date
2026-02-16

## Context
The product needs an AI Control Layer that can enforce governance, model controls, and cost-first behavior without coupling these responsibilities to LibreChat internals.

Current strategy requires:
- predictable tenant isolation for early commercial rollout,
- clear key ownership and security boundaries,
- provider-agnostic routing via an OpenAI-compatible interface,
- deployment simplicity on VPS infrastructure managed through Coolify,
- and Cloudflare-based traffic and gateway controls.

Historically, some references mentioned DigitalOcean and Nginx-oriented assumptions. Those no longer match the target operating model.

## Decision
1. **Control Layer is a separate proxy service**, not a LibreChat plugin.
   - LibreChat remains a temporary UI.
   - Control Layer owns policy enforcement, provider routing, audit, and memory governance boundaries.

2. **Tenant-per-VPS isolation** is the V1 deployment model.
   - Each customer gets a dedicated instance on Hetzner Cloud VPS.
   - V1 assumes single-admin operation per tenant instance.

3. **BYOK provider keys are managed via environment variables in Coolify**.
   - Provider keys are not stored in LibreChat.
   - Runtime configuration is injected at deployment level.

4. **Cloudflare AI Gateway is shared in V1**.
   - Shared gateway is the default for V1 efficiency.
   - Dedicated gateway per enterprise tenant is a future optional upgrade.

5. **Traefik replaces Nginx in deployment rationale**.
   - Reverse proxy is Traefik, managed by Coolify.
   - Documentation and operational assumptions must not depend on Nginx-specific setup.

## Alternatives considered
### A) LibreChat plugin-style control logic
- **Rejected**: creates tight coupling to UI lifecycle and limits portability to future custom UI.

### B) Shared multi-tenant Control Layer on one VPS in V1
- **Rejected for V1**: weaker isolation and noisier operational blast radius for early enterprise onboarding.

### C) Store provider keys directly in LibreChat configuration
- **Rejected**: violates clean boundary and key governance expectations.

### D) Dedicated Cloudflare AI Gateway per tenant from day one
- **Rejected for V1**: higher operational overhead and cost complexity too early.

### E) Continue Nginx-centric reverse proxy assumptions
- **Rejected**: does not match Coolify-native Traefik operations.

## Consequences
### Positive
- Clear architectural boundary between UI and control plane.
- Strong isolation posture in V1 with tenant-per-VPS.
- Cleaner secret management via Coolify env vars.
- Fast path to standardized ingress and routing with Traefik + Cloudflare.
- Easier migration away from LibreChat later.

### Trade-offs
- Higher infra footprint per tenant compared to shared multi-tenant hosting.
- More deployment objects to manage across customers.
- Shared Cloudflare AI Gateway requires careful tenant metadata tagging (`tenant_id`, `instance_id`) for observability and billing traceability.

### Follow-up implications
- Keep docs and backlog aligned with Hetzner + Coolify + Traefik baseline.
- Ensure audit events capture tenant metadata and cost telemetry.
- Re-evaluate dedicated gateway option when enterprise demand justifies it.
