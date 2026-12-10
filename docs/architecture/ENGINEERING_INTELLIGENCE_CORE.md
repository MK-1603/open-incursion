# OpenClone Universal Engineering Intelligence Core Architecture

The **Engineering Intelligence Core** is the central orchestration and capability routing layer of the OpenClone / OpenKryvex framework. It provides unified, deterministic interfaces for capability discovery, tool registration, specialized agent delegation, and external repository integrations.

```mermaid
flowchart TD
    UserReq["User Engineering Request"] --> Discovery["Capability Discovery Engine"]
    
    subgraph Core ["Universal Engineering Intelligence Core"]
        Discovery --> SkillReg["SkillRegistry (Intent-Based & Contracts)"]
        Discovery --> ToolReg["ToolRegistry (Health & Sandboxing)"]
        Discovery --> AgentReg["AgentRegistry (20 Departments & Lifecycle)"]
        Discovery --> IntegReg["IntegrationRegistry (10 Upstream Repositories)"]
    end
    
    subgraph Subsystems ["Specialized Intelligence Subsystems"]
        SkillReg --> DIEE["DIEE & UI/UX Anti-Slop (Hallmark / Impeccable / Taste)"]
        ToolReg --> AST["Graphify AST Knowledge Graph"]
        AgentReg --> Depts["20 Formal Engineering Departments"]
        IntegReg --> MLInt["20-Algorithm ML & Model Selection Engine"]
    end
    
    Subsystems --> Verification["Independent Goldfish Verification Gate"]
```

---

## 1. Core Registries

### 1.1 SkillRegistry
- **Intent Discovery**: Matches developer requests against keywords, negative triggers, and preconditions with intent relevance scoring `[0.0 - 1.0]`.
- **Execution Contracts**: Validates `required_inputs`, `preconditions`, `postconditions`, and timeout budgets before dispatch.
- **Duplicate & Conflict Detection**: Prevents overlapping or conflicting skills from co-activating.
- **Lifecycle & On-Demand Loading**: 6-tier maturity tracking (`L0_DISCOVERED` to `L5_VERIFIED`).

### 1.2 ToolRegistry
- **External Lifecycle**: Manages registration, installation commands, dependency verification, and periodic health checks (`check_health()`).
- **Permission Boundaries**: Enforces explicit required permissions (`read_workspace`, `network_http_get`, `sandbox_process`).

### 1.3 AgentRegistry
- **Specialized Workforce**: Registers specialized engineering agents across 4 tiers (`orchestrator`, `specialist`, `verifier`, `auditor`).
- **Delegation Lifecycle**: Tracks states (`IDLE`, `ASSIGNED`, `EXECUTING`, `COMPLETED`, `FAILED`).

### 1.4 IntegrationRegistry
Unified registry governing the 10 external repository integrations with explicit status tracking (`DISCOVERED`, `REVIEW_REQUIRED`, `INSTALLABLE`, `INSTALLED`, `CONFIGURED`, `VALIDATED`, `READY`, `DISABLED`, `FAILED`).

| Integration ID | Name | Upstream Repository | Category | Integration Method |
| :--- | :--- | :--- | :--- | :--- |
| `ponytail` | Ponytail Code Discipline | `DietrichGebert/ponytail` | Code Engineering | Agent Skill / Python Adapter |
| `hallmark` | Hallmark Anti-Slop Frontend | `Nutlope/hallmark` | Frontend Engineering | Agent Skill / Presets |
| `last30days` | Last30Days Research | `mvanhorn/last30days-skill` | Research Intelligence | Agent Skill / Grounding |
| `humanizer` | Humanizer Documentation | `blader/humanizer` | Documentation Intelligence | Internal Module |
| `impeccable` | Impeccable UI/UX Auditor | `pbakaus/impeccable` | UI/UX Engineering | Agent Skill / CSS Audit |
| `rea` | REA Reverse Engineering | `morluto/rea` | Reverse Engineering | CLI / Sandbox Adapter |
| `graphify` | Graphify Codebase Graph | `Graphify-Labs/graphify` | Codebase Intelligence | Internal AST Engine |
| `taste-skill` | Taste Skill Design Tokens | `senlindesign/taste-skill` | Design Intelligence | Design Tokens / Springs |
| `scrapling` | Scrapling Web Intelligence | `D4Vinci/Scrapling` | Web Intelligence | Python Package / Sandbox |
| `diagram-design`| Diagram Design Engine | `cathrynlavery/diagram-design`| Visual Engineering | Internal Diagram Renderer |

---

## 2. Selective Capability Discovery
The `CapabilityDiscoveryEngine` ensures that only relevant capabilities, tools, and agents are activated for a specific task. For example, a frontend task will selectively activate `hallmark`, `impeccable`, and `taste-skill` without spinning up reverse-engineering or machine-learning engines.


---

## 3. Unified Engineering Intelligence Architecture (v2.2.0 Upgrade)

1. **Departments (`src/openclone/workforce/departments.py`):** 20 canonical departments with descriptions, specializations, associated roles, required skills, associated technologies, collaboration graphs, expected deliverables, verification requirements, and keyword classification (`DepartmentRegistry.classify`).
2. **Engineering Roles (`src/openclone/engineering/roles.py`):** 120+ roles combining all workforce contracts with specialized Software, Platform/Infra, Systems, AI/ML/RAG, Data, AppSec/DevSecOps, QA/SDET, Observability/SRE, Design Systems, and Documentation roles (`EngineeringRoleRegistry`).
3. **Engineering Skills (`src/openclone/engineering/skills.py`):** Bridged cleanly with `src/openclone/skills/engine.py` (`SkillRegistry`), supporting 5 proficiency levels (`FOUNDATIONAL` -> `EXPERT`), prerequisite DAG resolution (`React -> Next.js -> Server Components -> Full-Stack Next.js`), and verified evidence kept distinct from declared proficiency.
4. **Technology Catalog (`src/openclone/engineering/technologies.py`):** Categorized across Languages, Frontend, Backend, Database, AI, and Infrastructure with compatibility graphs.
5. **Tool Registry Mapping (`src/openclone/intelligence/tool_registry.py`):** Distinguishes `developer_tool`, `runtime`, `executable_capability`, and `external_service`, indexed by department, role, skill, technology, and agent with live availability verification (`verify_tool_availability`).
6. **Engineering Knowledge Graph (`src/openclone/engineering/graph.py`):** Typed relational graph (`BELONGS_TO`, `REQUIRES_ROLE`, `REQUIRES_SKILL`, `USES_TECHNOLOGY`, `USES_TOOL`, `SUPPORTED_BY_AGENT`, `DEPENDS_ON`, `COLLABORATES_WITH`, `PRODUCES`, `VERIFIED_BY`), duplicate protection, consistency validation, and BFS traversal.
7. **SQLite Persistence (`src/openclone/engineering/persistence.py`):** Schema-versioned relational tables (`ei_departments`, `ei_roles`, `ei_skills`, `ei_technologies`, `ei_tools`, `ei_agents`, `ei_graph_edges`, `ei_capability_evidence`, `ei_audit_history`) with foreign keys, indexes, and rollback support.
8. **Task Routing (`src/openclone/engineering/task_routing.py`):** Classifies complexity and selects disjoint `PRIMARY_ROLES`, `SUPPORTING_ROLES`, `REVIEW_ROLES`, and `VERIFICATION_ROLES` with configurable scoring and clarification escalation on low confidence (`< 0.65`).
9. **Agent Capability Mapping & Collaboration (`src/openclone/intelligence/agent_registry.py`, `src/openclone/engineering/collaboration.py`):** Enforces `Role != Agent != Skill != Tool` and coordinates ordered `CollaborationContract` handoffs via `UniversalMasterOrchestrator`.
10. **Capability Validation, Gap Analysis & Assessment (`src/openclone/engineering/validation.py`, `gap_analysis.py`, `assessment.py`):** Separates `DECLARED`, `AVAILABLE`, `IMPLEMENTED`, `EXECUTABLE`, and `VERIFIED`; compares requirements against live `ReverseEngineeringEngine` findings; supports reusable repo assessment (`assess_manmadhan_hub()` reports `PENDING_REPOSITORY` honestly when repo is absent locally).
11. **18-Stage Unified Workflow & Controlled Evolution (`src/openclone/engineering/workflow.py`, `evolution.py`, `service.py`):** Connects Project Intelligence -> Routing -> Validation -> Collaboration -> Harness & Loop -> Quality Gate -> Independent Verification; evolution proposals require human reviewer sign-off before registration.
