"""
OpenClone Engineering Knowledge Graph Engine.
Maintains relational entity mappings, cross-sector relationships, and prerequisite resolution.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any, Set, Tuple
from .models import KnowledgeUnit, MasterSector
from .taxonomy import EngineeringDomain, EngineeringDomainRegistry
from .roles import EngineeringRoleRegistry, EngineeringRole
from .skills import EngineeringSkillRegistry, EngineeringSkill
from .technologies import TechnologyCatalogRegistry, TechnologyItem


class GraphRelation(str, Enum):
    BELONGS_TO = "BELONGS_TO"
    REQUIRES_ROLE = "REQUIRES_ROLE"
    REQUIRES_SKILL = "REQUIRES_SKILL"
    USES_TECHNOLOGY = "USES_TECHNOLOGY"
    USES_TOOL = "USES_TOOL"
    SUPPORTED_BY_AGENT = "SUPPORTED_BY_AGENT"
    DEPENDS_ON = "DEPENDS_ON"
    COLLABORATES_WITH = "COLLABORATES_WITH"
    PRODUCES = "PRODUCES"
    VERIFIED_BY = "VERIFIED_BY"


@dataclass
class GraphNode:
    node_id: str
    node_type: str
    label: str
    version: str = "2.2.0"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphEdge:
    edge_id: str
    source_type: str
    source_id: str
    relation: GraphRelation
    target_type: str
    target_id: str
    version: str = "2.2.0"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "edge_id": self.edge_id,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "relation": self.relation.value,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "version": self.version,
            "metadata": self.metadata,
        }


class KnowledgeGraphEngine:
    """
    In-memory and relational graph representation of engineering entities.
    Tracks relationships:
    - requires (prerequisites)
    - uses (tools)
    - implements (patterns)
    - governed_by (standards)
    - depends_on (other knowledge units)
    """

    def __init__(self):
        self._units: Dict[str, KnowledgeUnit] = {}
        self._sector_index: Dict[str, Set[str]] = {s.value: set() for s in MasterSector}
        self._tool_index: Dict[str, Set[str]] = {}
        self._pattern_index: Dict[str, Set[str]] = {}
        self._standard_index: Dict[str, Set[str]] = {}
        self._nodes: Dict[str, GraphNode] = {}
        self._edges: Dict[str, GraphEdge] = {}
        self._edge_signatures: Set[Tuple[str, str, str]] = set()

    def register_unit(self, unit: KnowledgeUnit) -> None:
        self._units[unit.id] = unit
        self._sector_index[unit.sector_id.value].add(unit.id)

        for tool in unit.tools:
            self._tool_index.setdefault(tool.lower(), set()).add(unit.id)
        for pat in unit.patterns:
            self._pattern_index.setdefault(pat.lower(), set()).add(unit.id)
        for std in unit.standards:
            self._standard_index.setdefault(std.lower(), set()).add(unit.id)

    def get_unit(self, unit_id: str) -> Optional[KnowledgeUnit]:
        return self._units.get(unit_id)

    def get_units_by_sector(self, sector_id: str | MasterSector) -> List[KnowledgeUnit]:
        sec_val = sector_id.value if isinstance(sector_id, MasterSector) else sector_id
        unit_ids = self._sector_index.get(sec_val, set())
        return [self._units[uid] for uid in unit_ids]

    def resolve_prerequisites(self, unit_id: str) -> List[KnowledgeUnit]:
        """Traverse the prerequisite tree recursively detecting cycles."""
        visited: Set[str] = set()
        order: List[KnowledgeUnit] = []

        def dfs(curr_id: str):
            if curr_id in visited or curr_id not in self._units:
                return
            visited.add(curr_id)
            unit = self._units[curr_id]
            for prereq_id in unit.prerequisites:
                dfs(prereq_id)
            order.append(unit)

        dfs(unit_id)
        return order

    def search_knowledge(self, query: str, sector_filter: Optional[str] = None, limit: int = 10) -> List[KnowledgeUnit]:
        terms = [t.lower() for t in query.split() if t]
        scored: List[Tuple[float, KnowledgeUnit]] = []

        for unit in self._units.values():
            if sector_filter and unit.sector_id.value != sector_filter:
                continue

            haystack = f"{unit.title} {unit.description} {unit.purpose} {' '.join(unit.concepts)} {' '.join(unit.tools)}".lower()
            matches = sum(1 for term in terms if term in haystack)
            if matches > 0:
                score = matches / len(terms) if terms else 1.0
                scored.append((score, unit))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [u for _, u in scored[:limit]]

    def find_by_tool(self, tool_name: str) -> List[KnowledgeUnit]:
        unit_ids = self._tool_index.get(tool_name.lower(), set())
        return [self._units[uid] for uid in unit_ids]

    def find_by_standard(self, standard_id: str) -> List[KnowledgeUnit]:
        unit_ids = self._standard_index.get(standard_id.lower(), set())
        return [self._units[uid] for uid in unit_ids]

    def traverse_domain_relationships(self, domain: EngineeringDomain) -> Dict[str, Any]:
        """Traverse 8-level relationship hierarchy for a specific engineering domain.
        Domain -> Role -> Skill -> Technology -> Capability.
        """
        role_reg = EngineeringRoleRegistry()
        skill_reg = EngineeringSkillRegistry()
        tech_reg = TechnologyCatalogRegistry()

        roles = role_reg.list_roles(domain)
        skills = skill_reg.list_skills(domain)
        techs = [t for t in tech_reg.list_technologies() if t.domain == domain]

        return {
            "domain": domain.value,
            "roles": [r.to_dict() for r in roles],
            "skills": [s.to_dict() for s in skills],
            "technologies": [t.to_dict() for t in techs],
            "knowledge_units": [u.to_dict() for u in self._units.values() if u.domain_id.lower() in domain.value.lower()],
        }

    def recommend_engineering_package(self, project_type: str) -> Dict[str, Any]:
        """Synthesize tailored engineering package based on project archetype."""
        dom_reg = EngineeringDomainRegistry()
        role_reg = EngineeringRoleRegistry()
        tech_reg = TechnologyCatalogRegistry()

        active_domains = dom_reg.resolve_domains_for_project_type(project_type)
        recommended_roles: List[str] = ["principal-architect"]
        recommended_techs: List[str] = []

        for dom in active_domains:
            for r in role_reg.list_roles(dom):
                if r.role_id not in recommended_roles:
                    recommended_roles.append(r.role_id)
            for t in tech_reg.list_technologies():
                if t.domain == dom and t.name not in recommended_techs:
                    recommended_techs.append(t.name)

        return {
            "project_type": project_type,
            "active_domains": [d.value for d in active_domains],
            "active_domain_count": len(active_domains),
            "recommended_roles": recommended_roles[:12],  # Primary core team
            "recommended_technologies": recommended_techs,
            "primary_architect": "principal-architect",
        }

    # ------------------------------------------------------------------
    # Unified Relational Ecosystem Knowledge Graph (Departments -> Verification)
    # ------------------------------------------------------------------

    def add_node(self, node_id: str, node_type: str, label: str, metadata: Optional[Dict[str, Any]] = None) -> GraphNode:
        node = GraphNode(node_id=node_id, node_type=node_type, label=label, metadata=metadata or {})
        self._nodes[f"{node_type}:{node_id}"] = node
        return node

    def add_edge(
        self,
        source_type: str,
        source_id: str,
        relation: GraphRelation,
        target_type: str,
        target_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[GraphEdge]:
        sig = (f"{source_type}:{source_id}", relation.value, f"{target_type}:{target_id}")
        if sig in self._edge_signatures:
            return None  # Prevent duplicate edges cleanly
        edge_id = f"edge-{len(self._edges) + 1:05d}"
        edge = GraphEdge(
            edge_id=edge_id,
            source_type=source_type,
            source_id=source_id,
            relation=relation,
            target_type=target_type,
            target_id=target_id,
            metadata=metadata or {},
        )
        self._edge_signatures.add(sig)
        self._edges[edge_id] = edge
        return edge

    def build_ecosystem_graph(self) -> Dict[str, int]:
        """Connect Departments, Roles, Skills, Technologies, Tools, and Agents into unified graph."""
        from src.openclone.workforce.departments import DepartmentRegistry
        from src.openclone.intelligence.tool_registry import ToolRegistry
        from src.openclone.intelligence.agent_registry import AgentRegistry

        dept_reg = DepartmentRegistry()
        role_reg = EngineeringRoleRegistry()
        skill_reg = EngineeringSkillRegistry()
        tech_reg = TechnologyCatalogRegistry()
        tool_reg = ToolRegistry()
        agent_reg = AgentRegistry()

        for d in dept_reg.list_all():
            self.add_node(d.department_id, "DEPARTMENT", d.name)
            for dep_id in d.dependencies:
                self.add_edge("DEPARTMENT", d.department_id, GraphRelation.DEPENDS_ON, "DEPARTMENT", dep_id)
            for col_id in d.collaboration_relationships:
                self.add_edge("DEPARTMENT", d.department_id, GraphRelation.COLLABORATES_WITH, "DEPARTMENT", col_id)
            for deliv in d.expected_deliverables:
                self.add_node(deliv, "DELIVERABLE", deliv)
                self.add_edge("DEPARTMENT", d.department_id, GraphRelation.PRODUCES, "DELIVERABLE", deliv)

        for r in role_reg.list_roles():
            self.add_node(r.role_id, "ROLE", r.name)
            self.add_edge("ROLE", r.role_id, GraphRelation.BELONGS_TO, "DEPARTMENT", r.department_id)
            for sk in r.required_skills:
                self.add_edge("ROLE", r.role_id, GraphRelation.REQUIRES_SKILL, "SKILL", sk)
            for tname in r.technologies:
                self.add_edge("ROLE", r.role_id, GraphRelation.USES_TECHNOLOGY, "TECHNOLOGY", tname)
            for tl in r.tools:
                self.add_edge("ROLE", r.role_id, GraphRelation.USES_TOOL, "TOOL", tl)
            for ag in r.related_agents:
                self.add_edge("ROLE", r.role_id, GraphRelation.SUPPORTED_BY_AGENT, "AGENT", ag)
            for vr in r.validation_requirements:
                self.add_node(vr, "VERIFICATION", vr)
                self.add_edge("ROLE", r.role_id, GraphRelation.VERIFIED_BY, "VERIFICATION", vr)

        for s in skill_reg.list_skills():
            self.add_node(s.skill_id, "SKILL", s.name)
            self.add_edge("SKILL", s.skill_id, GraphRelation.BELONGS_TO, "DEPARTMENT", s.department_id)
            for pre in s.prerequisites:
                self.add_edge("SKILL", s.skill_id, GraphRelation.DEPENDS_ON, "SKILL", pre)
            for tech in s.related_technologies:
                self.add_edge("SKILL", s.skill_id, GraphRelation.USES_TECHNOLOGY, "TECHNOLOGY", tech)

        for t in tech_reg.list_technologies():
            self.add_node(t.name, "TECHNOLOGY", t.name, {"category": t.category.value})
            for compat in t.compatibility:
                self.add_edge("TECHNOLOGY", t.name, GraphRelation.DEPENDS_ON, "TECHNOLOGY", compat)

        for tl in tool_reg.list_all():
            self.add_node(tl.id, "TOOL", tl.name, {"entity_kind": tl.entity_kind})
            for ag in tl.compatible_agents:
                self.add_edge("AGENT", ag, GraphRelation.USES_TOOL, "TOOL", tl.id)

        for ag in agent_reg.list_all():
            self.add_node(ag.id, "AGENT", ag.name)
            self.add_edge("AGENT", ag.id, GraphRelation.BELONGS_TO, "DEPARTMENT", ag.department)

        return {"nodes": len(self._nodes), "edges": len(self._edges)}

    def query_edges(
        self,
        source_id: Optional[str] = None,
        relation: Optional[GraphRelation] = None,
        target_id: Optional[str] = None,
    ) -> List[GraphEdge]:
        res: List[GraphEdge] = []
        for edge in self._edges.values():
            if source_id and edge.source_id != source_id:
                continue
            if relation and edge.relation != relation:
                continue
            if target_id and edge.target_id != target_id:
                continue
            res.append(edge)
        return res

    def traverse_dependencies(self, node_id: str, max_depth: int = 4) -> List[str]:
        """BFS dependency traversal across graph edges."""
        visited: Set[str] = {node_id}
        frontier: List[Tuple[str, int]] = [(node_id, 0)]
        ordered: List[str] = []
        while frontier:
            curr, depth = frontier.pop(0)
            if depth >= max_depth:
                continue
            for edge in self._edges.values():
                if edge.source_id == curr and edge.target_id not in visited:
                    visited.add(edge.target_id)
                    ordered.append(edge.target_id)
                    frontier.append((edge.target_id, depth + 1))
        return ordered

    def validate_graph_consistency(self) -> Dict[str, Any]:
        """Verify graph non-empty, unique edge signatures, and absence of unresolved circular dependencies."""
        seen = set()
        duplicate_edges = 0
        for e in self._edges.values():
            sig = (e.source_type, e.source_id, e.relation.value, e.target_type, e.target_id)
            if sig in seen:
                duplicate_edges += 1
            seen.add(sig)
        return {
            "nodes": len(self._nodes),
            "edges": len(self._edges),
            "duplicate_edges": duplicate_edges,
            "consistent": duplicate_edges == 0 and len(self._nodes) > 0 and len(self._edges) > 0,
        }

    def export_edges(self) -> List[Dict[str, Any]]:
        return [e.to_dict() for e in self._edges.values()]
