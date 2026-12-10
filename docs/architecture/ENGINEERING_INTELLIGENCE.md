# Engineering Intelligence (`src/openclone/engineering/` & `src/openclone/intelligence/`)

- **`EngineeringIntelligenceService` (`engineering/service.py`):** Unified API connecting Department, Role (`roles.py`), Skill (`skills.py`), Technology (`technologies.py`), Tool (`intelligence/tool_registry.py`), and Agent (`intelligence/agent_registry.py`) registries.
- **`EngineeringDisciplineRegistry` (`engineering/disciplines.py`):** 155 disciplines across 23 canonical domains.
- **Task Routing, Gap Analysis & Persistence:** `TaskRouter`, `EngineeringGapAnalyzer`, `ProjectAssessmentEngine`, `RegistryEvolutionManager`, `KnowledgeGraphEngine`, and SQLite `EngineeringIntelligenceStore`.
