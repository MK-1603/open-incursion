---
id: backend-engineering
name: backend-engineering
version: 2.2.0
category: backend
description: Production backend architecture, typed API contracts, server-side authorization, ACID transactions, rate limiting, structured observability, and Database/AI orchestration.
precedence: 19
maturity: L5_VERIFIED
---

# Backend Engineering Skill (`backend-engineering`)

**Version:** `2.2.0` | **Category:** `backend` | **Precedence:** `19` | **Maturity:** `L5_VERIFIED`  
**Governing Standard:** Open Incursion Universal Engineering Intelligence  

---

## 1. Purpose & Architectural Role

Coordinates the service layer between [frontend-engineering](../frontend-engineering/SKILL.md), [database-engineering](../database-engineering/SKILL.md), and [ai-engineering](../ai-engineering/SKILL.md). Enforces clean modular boundaries, strict schema validation at ingress, deterministic server-side authorization, and resilient persistence.

---

## 2. Core Engineering Domains & Quality Gates

1. **Contract-First API Design ([api-engineering](../api-engineering/SKILL.md)):**
   - Author typed OpenAPI 3.1 / Zod / Pydantic schemas matching frontend form & state contracts before implementing handlers.
   - Return standardized RFC 7807 error envelopes with correlation `trace_id`; never expose stack traces or raw SQL errors.
2. **Authentication, Server AuthZ & Tenant Isolation:**
   - Validate identity, RBAC permissions, and resource ownership on **every** private route server-side.
   - Never trust client-supplied `tenant_id` or role flags without signed session verification.
3. **Resilience, Rate Limiting & Idempotency ([rate-limit-engineering](../rate-limit-engineering/SKILL.md)):**
   - Enforce `Idempotency-Key` checks on state-mutating `POST`/`PATCH` routes and payment/order workflows.
   - Apply tiered sliding-window / token-bucket rate limiters (`HTTP 429` + `Retry-After`) and explicit outbound timeouts with jittered backoff.
4. **Clean Service Boundaries & Transactions ([backend-architecture](../backend-architecture/SKILL.md)):**
   - Isolate transport controllers, domain services, and repository adapters.
   - Wrap multi-entity writes in explicit ACID database transactions or transactional outbox queues.
5. **Observability & Secret Hygiene:**
   - Emit structured single-line JSON logs with redacted credentials and OpenTelemetry spans across frontend -> backend -> database -> AI calls.

---

## 3. Step-by-Step Cross-Stack Flow

1. **Intake <- Frontend ([frontend-engineering](../frontend-engineering/SKILL.md)):** Verify required API endpoints, pagination cursors, validation messages, and SSE/WebSocket streams needed by the spatial UI floorplan.
2. **Service Implementation:** Build stateless request handlers with schema validation, auth guards, and deterministic unit/integration tests.
3. **Persistence Handoff -> Database ([database-engineering](../database-engineering/SKILL.md)):** Align ORM/query repositories with indexed tables, RLS policies, and Expand-and-Contract zero-downtime migrations.
4. **Model Gateway Handoff -> AI ([ai-engineering](../ai-engineering/SKILL.md)):** Route LLM, embedding, and tool invocations behind backend quota limits, secret redaction, and structured output validators.

---

## 4. Verification Checklist

- [ ] Request/response schema validation active on 100% of endpoints
- [ ] Server-side authZ and tenant ownership tests passing
- [ ] Explicit DB transactions wrapping multi-step mutations
- [ ] Zero secrets in logs, errors, or client responses
- [ ] Automated API integration and idempotency tests pass
