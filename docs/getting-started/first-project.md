# First Project

Open Incursion enforces a strict **planning-only boundary**: `PlanningEngine` generates structured 16-section implementation plans and read-only repository audits without mutating target repository files.

## 1. Execute a Planning Run via REST API

Start the server (`open-incursion`), then submit a planning request to `POST /api/v1/planning/execute`:

```bash
curl -X POST http://127.0.0.1:8787/api/v1/planning/execute \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "demo-project",
    "mode": "new_project",
    "title": "Customer Portal",
    "description": "Self-service web portal with RBAC",
    "project_type": "web_app",
    "requirements": [
      "Support role-based access control",
      "Provide REST API health monitoring"
    ]
  }'
```

Supported `mode` values:
- `new_project`: 20-stage structured discovery and planning workflow (`TWENTY_STAGES`).
- `existing_project`: Read-only repository audit with evidence classification (`AuditFinding`).
- `implementation_planning`: Sequenced implementation roadmap and work breakdown.

The response includes the 16-section `plan`, the persisted `memory_record` (`PROPOSED` state in `MemoryEngine`), `requirement_record_ids`, AI `routing` metadata, and `"boundary_enforced": true`.

## 2. Inspect Project Memory & Core MCP

Query the persisted memory records and conflict report for `demo-project`:

```bash
curl "http://127.0.0.1:8787/api/v1/memory?project_id=demo-project"
```

The plan and requirements are also synced read-only to `OpenIncursionCoreMcpServer`, visible via `/api/v1/mcp/core`.

## 3. Run an Independent Review

Submit the generated `plan_id` (for example, `plan-...` from the planning response) to `POST /api/v1/review/run`:

```bash
curl -X POST http://127.0.0.1:8787/api/v1/review/run \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "demo-project",
    "artifact_id": "<plan_id>",
    "fresh_context_available": true
  }'
```

`IndependentReviewEngine` builds an isolated `ReviewPacket` (stripping drafter conversation/reasoning keys) and runs independent reviewers (`AG-113`..`AG-116`). If `fresh_context_available` is `false`, the review honestly reports `NOT_PERFORMED_NO_ISOLATION` rather than simulating independence.

## 4. Using Python Directly

You can also drive `MasterOrchestrator` directly in Python:

```python
from src.open_incursion.engine.master import MasterOrchestrator

orchestrator = MasterOrchestrator()
plan_result = orchestrator.execute_planning(
    project_id="demo-project",
    mode="new_project",
    title="Customer Portal",
    description="Self-service web portal with RBAC",
)
plan_id = plan_result["plan"]["plan_id"]
review_result = orchestrator.run_independent_review(
    project_id="demo-project",
    artifact_id=plan_id,
    fresh_context_available=True,
)
```
