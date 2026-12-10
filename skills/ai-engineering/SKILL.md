---
id: ai-engineering
name: ai-engineering
version: 2.2.0
category: ai-ml
description: Production LLM orchestration, RAG/pgvector pipelines, Context7 documentation grounding, structured JSON/Pydantic outputs, deterministic guardrails, secret redaction, and evaluation suites.
precedence: 22
maturity: L5_VERIFIED
---

# AI Engineering Skill (`ai-engineering`)

**Version:** `2.2.0` | **Category:** `ai-ml` | **Precedence:** `22` | **Maturity:** `L5_VERIFIED`  
**Governing Standard:** Open Incursion Universal Engineering Intelligence  

---

## 1. Purpose & Full-Stack Position

Governs LLM inference, retrieval-augmented generation (RAG), embedding pipelines, agentic tool execution, and evaluation harnesses as the intelligence layer wired directly to [database-engineering](../database-engineering/SKILL.md), [backend-engineering](../backend-engineering/SKILL.md), [frontend-engineering](../frontend-engineering/SKILL.md), and [ui-ux-engineering](../ui-ux-engineering/SKILL.md).

---

## 2. Core AI Engineering Standards & Quality Gates

1. **Structured Deterministic Outputs:**
   - Enforce strict JSON Schema / Zod / Pydantic output contracts on all structured model calls; validate and retry malformed responses automatically rather than trusting raw prose.
2. **Grounded Retrieval & Vector Schema ([database-engineering](../database-engineering/SKILL.md)):**
   - Isolate RAG chunks per tenant (`tenant_id` filter enforced before vector similarity scoring).
   - Store chunk hashes, source citations, and model embedding versions so re-indexing never mixes incompatible vector spaces.
   - Use **Context7** or verified official docs for up-to-date SDK/API patterns instead of stale training-cutoff guesses.
3. **Security, Secret Redaction & Prompt Injection Defense:**
   - Treat retrieved documents, user uploads, and tool outputs as untrusted data; sanitize before prompt assembly and validate tool arguments against explicit allowlists.
   - Apply multi-pass secret redaction on prompts, tool traces, and streamed outputs; keep all provider keys strictly server-side behind [backend-engineering](../backend-engineering/SKILL.md).
4. **Token Budgets, Routing & Fallback Resilience:**
   - Enforce per-request max tokens, rate-limit budgets, exponential backoff retries, and deterministic model/cache fallbacks on provider degradation.
5. **Evaluation & Verification Harness:**
   - Ship golden-dataset regression evals measuring groundedness, schema compliance, latency, and injection refusal before promotion.

---

## 3. End-to-End Cross-Stack Flow

1. **Architecture Intake ([universal-project-intelligence](../universal-project-intelligence/SKILL.md)):** Classify AI capabilities, privacy boundaries, and cost/latency SLOs.
2. **Persistence & Vectors <- ([database-engineering](../database-engineering/SKILL.md)):** Bind embedding tables, HNSW indexes, conversation state, and append-only audit ledgers.
3. **Gateway & Quota Enforcement <- ([backend-engineering](../backend-engineering/SKILL.md)):** Expose authenticated SSE/WebSocket streaming routes with `Idempotency-Key` and token quota accounting.
4. **Streaming & Citations UX -> ([frontend-engineering](../frontend-engineering/SKILL.md)) + ([ui-ux-engineering](../ui-ux-engineering/SKILL.md)):** Stream structured cards, loading skeletons, retry controls, and verifiable source badges seamlessly inside the 12-column spatial floorplan.

---

## 4. Verification Checklist

- [ ] JSON Schema / Pydantic output validation verified across edge cases
- [ ] Tenant-scoped vector retrieval tested (zero cross-tenant leakage)
- [ ] Prompt-injection & secret-redaction checks passing
- [ ] Token budget limits, timeouts, and fallback handlers verified
- [ ] Golden evaluation suite passes with zero hallucinated source citations
