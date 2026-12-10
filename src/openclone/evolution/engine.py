"""Unified OpenClone Evolution Engine (OEE) coordinating all 12 services & 4-level governance."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from src.openclone.evolution.discovery import (
    RawDiscovery,
    SourceAdapter,
    SourceHealth,
    build_default_adapters,
)
from src.openclone.evolution.feedback import FeedbackLoopEngine
from src.openclone.evolution.gap_detector import CapabilityGapDetector, GapProposal
from src.openclone.evolution.knowledge import KnowledgeEvolutionEngine
from src.openclone.evolution.reporting import DailyIntelligenceReporter
from src.openclone.evolution.scheduler import EvolutionScheduler, ScheduleConfig
from src.openclone.evolution.store import EvolutionStore
from src.openclone.evolution.verification import (
    CredibilityTier,
    EvaluatedDiscovery,
    SourceVerificationPipeline,
)
from src.openclone.self_upgrade.engine import SelfUpgradeEngine
from src.openclone.self_upgrade.executor import UpgradePatch
from src.openclone.self_upgrade.planner import UpgradePlan
from src.openclone.system_intel.engine import SystemIntelligenceEngine


class EvolutionEngine:
    """Master coordinator for OpenClone's continuous self-evolution lifecycle."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        adapters: Optional[List[SourceAdapter]] = None,
        schedule_config: Optional[ScheduleConfig] = None,
    ):
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.db_path = self.workspace_root / ".openclone" / "evolution.db"
        self.store = EvolutionStore(self.db_path)
        self.system_intel = SystemIntelligenceEngine(self.workspace_root)
        self.adapters: List[SourceAdapter] = adapters if adapters is not None else build_default_adapters()
        self.verifier = SourceVerificationPipeline()
        self.gap_detector = CapabilityGapDetector(self.store, self.system_intel)
        self.knowledge = KnowledgeEvolutionEngine(self.store)
        self.reporter = DailyIntelligenceReporter(self.store, self.system_intel)
        self.feedback = FeedbackLoopEngine(self.store)
        self.self_upgrade = SelfUpgradeEngine(self.workspace_root)
        self.scheduler = EvolutionScheduler(
            store=self.store,
            scan_callback=self._scheduled_scan_dispatch,
            config=schedule_config,
        )

    def _scheduled_scan_dispatch(self, scan_type: str) -> Dict[str, Any]:
        if scan_type == "daily":
            return self.check_and_auto_upgrade_daily()
        return self.run_discovery_scan(scan_type=scan_type)

    @staticmethod
    def _parse_semver(version_str: str) -> tuple:
        import re
        nums = [int(x) for x in re.findall(r"\d+", str(version_str or "0"))]
        while len(nums) < 3:
            nums.append(0)
        return tuple(nums[:3])

    def check_and_auto_upgrade_daily(
        self,
        installed_versions: Optional[Dict[str, str]] = None,
        workspace_id: str = "default",
    ) -> Dict[str, Any]:
        """Daily full-system check & version-based auto-upgrade (Level 1/2 auto, Level 3/4 staged)."""
        health = self.system_intel.generate_health_report()
        scan = self.run_discovery_scan(scan_type="daily", workspace_id=workspace_id)
        current = dict(installed_versions or {})

        # Load current skill versions from disk if not explicitly supplied
        if not current:
            skills_dir = self.workspace_root / "skills"
            if skills_dir.exists():
                import re
                for sd in skills_dir.iterdir():
                    sfile = sd / "SKILL.md"
                    if sfile.exists():
                        txt = sfile.read_text(encoding="utf-8", errors="ignore")[:600]
                        m = re.search(r"version:\s*v?([0-9]+\.[0-9]+\.[0-9]+)", txt)
                        if m:
                            current[sd.name] = m.group(1)

        auto_upgraded: List[Dict[str, Any]] = []
        staged_for_approval: List[Dict[str, Any]] = []

        for disc in self.list_discoveries(limit=100):
            if disc["status"] != "VERIFIED":
                continue
            name = disc["name"]
            new_ver = disc["version"]
            old_ver = current.get(name)
            if old_ver and self._parse_semver(new_ver) > self._parse_semver(old_ver):
                # Level 1/2 metadata/knowledge auto-upgrade
                k_res = self.knowledge.upsert_knowledge(
                    topic=f"version:{name}",
                    category=disc["category"],
                    source_url=disc["source_url"],
                    source_title=f"{name} {new_ver}",
                    source_type=disc["source_type"],
                    content_summary=f"Auto-upgraded metadata from {old_ver} to {new_ver}: {disc['summary']}",
                    confidence=float(disc["confidence"]),
                    publication_date=disc["release_date"],
                    related_technologies=[name],
                    workspace_id=workspace_id,
                )
                self.store.emit_event(
                    "AUTO_UPGRADED_VERSION",
                    "EvolutionEngine",
                    {"name": name, "from_version": old_ver, "to_version": new_ver, "knowledge": k_res},
                )
                auto_upgraded.append({"name": name, "from": old_ver, "to": new_ver, "level": 2})

                # Stage Level-3 integration upgrade proposal (deduplicated) for code/skill sync
                target = f"upgrade:{name}:{new_ver}"
                with self.store.connect() as conn:
                    exists = conn.execute(
                        "SELECT proposal_id FROM update_proposals WHERE target_module = ?",
                        (target,),
                    ).fetchone()
                if not exists:
                    prop = self.submit_update_proposal(
                        update_level=3,
                        title=f"Upgrade {name} from {old_ver} to {new_ver}",
                        description=f"Verified newer release {new_ver} discovered at {disc['source_url']}",
                        target_module=target,
                    )
                    staged_for_approval.append(prop)

        report = self.reporter.generate_report()
        return {
            "status": "DAILY_CHECK_COMPLETED",
            "system_health_status": health.overall_status,
            "scan": scan,
            "auto_upgraded": auto_upgraded,
            "staged_for_approval": staged_for_approval,
            "daily_report_id": report["report_id"],
        }

    def register_adapter(self, adapter: SourceAdapter) -> None:
        self.adapters.append(adapter)

    def run_discovery_scan(self, scan_type: str = "daily", workspace_id: str = "default") -> Dict[str, Any]:
        """Execute discovery -> 15-point verification -> deduplication -> knowledge/gap update."""
        started_at = datetime.now(timezone.utc).isoformat()
        scan_id = f"scan-{uuid.uuid4().hex[:8]}"
        health_report = self.system_intel.generate_health_report()
        cap_inv = self.system_intel.get_capability_inventory()
        existing_caps = health_report.modules + cap_inv["mcp_tools"]

        raw_items: List[RawDiscovery] = []
        errors: List[Dict[str, str]] = []
        for adapter in self.adapters:
            try:
                raw_items.extend(adapter.fetch())
            except Exception as exc:
                errors.append({"adapter": adapter.name, "url": adapter.url, "error": str(exc)})

        stored_count = 0
        deduplicated_count = 0
        unverified_count = 0
        evaluated_list: List[Dict[str, Any]] = []

        now = datetime.now(timezone.utc).isoformat()
        for raw in raw_items:
            ev = self.verifier.evaluate(raw, existing_capabilities=existing_caps)
            content_hash = self.store.compute_hash(raw.name.lower(), raw.category, raw.version, raw.source_url)

            if ev.credibility == CredibilityTier.OFFICIAL_VERIFIED:
                status = "VERIFIED"
            elif ev.credibility == CredibilityTier.DEPRECATED:
                status = "DEPRECATED"
            else:
                status = "UNVERIFIED"
                unverified_count += 1

            with self.store.connect() as conn:
                existing = conn.execute(
                    "SELECT id FROM discoveries WHERE content_hash = ?",
                    (content_hash,),
                ).fetchone()
                if existing:
                    deduplicated_count += 1
                    continue

                disc_id = f"disc-{uuid.uuid4().hex[:10]}"
                conn.execute(
                    """
                    INSERT INTO discoveries (
                        id, name, category, source_url, source_type, version, release_date,
                        retrieved_at, last_verified_at, credibility, confidence, summary,
                        recommendation, status, content_hash, workspace_id, raw_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        disc_id, raw.name, raw.category, raw.source_url, raw.source_type,
                        raw.version, raw.release_date, now,
                        now if status == "VERIFIED" else None,
                        ev.credibility, ev.confidence_level, ev.description,
                        ev.recommendation, status, content_hash, workspace_id,
                        json.dumps(ev.to_dict()),
                    ),
                )
                stored_count += 1

            # LEVEL 1 automatic knowledge update ONLY for Official and verified discoveries
            if status == "VERIFIED":
                self.knowledge.upsert_knowledge(
                    topic=f"{raw.category}:{raw.name}",
                    category=raw.category,
                    source_url=raw.source_url,
                    source_title=raw.source_title,
                    source_type=raw.source_type,
                    content_summary=ev.description,
                    confidence=ev.confidence_level,
                    publication_date=raw.release_date,
                    related_technologies=[raw.name],
                    workspace_id=workspace_id,
                )

            evaluated_list.append({"name": raw.name, "status": status, "credibility": ev.credibility})

        gaps = self.gap_detector.detect_gaps()
        feedback_proposals = self.feedback.analyze_weaknesses()
        completed_at = datetime.now(timezone.utc).isoformat()
        scan_status = "SUCCEEDED" if (not errors or stored_count > 0 or deduplicated_count > 0) else "PARTIAL_ERROR"
        if errors and len(errors) == len(self.adapters) and not raw_items:
            scan_status = "ALL_SOURCES_UNAVAILABLE"

        with self.store.connect() as conn:
            conn.execute(
                """
                INSERT INTO scan_history (
                    scan_id, scan_type, status, sources_queried, discoveries_found,
                    errors_json, started_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    scan_id, scan_type, scan_status, len(self.adapters),
                    stored_count, json.dumps(errors), started_at, completed_at,
                ),
            )

        self.store.emit_event(
            "SCAN_COMPLETED",
            "EvolutionEngine",
            {
                "scan_id": scan_id,
                "scan_type": scan_type,
                "status": scan_status,
                "stored": stored_count,
                "deduplicated": deduplicated_count,
                "gaps_detected": len(gaps),
            },
        )
        return {
            "scan_id": scan_id,
            "scan_type": scan_type,
            "status": scan_status,
            "sources_queried": len(self.adapters),
            "raw_count": len(raw_items),
            "stored_count": stored_count,
            "deduplicated_count": deduplicated_count,
            "unverified_count": unverified_count,
            "gaps_detected": len(gaps),
            "feedback_proposals": len(feedback_proposals),
            "errors": errors,
            "evaluated": evaluated_list,
        }

    # --- 4-Level Governance & Safe Self-Upgrade (Phases 13 & 15) ---

    def submit_update_proposal(
        self,
        update_level: int,
        title: str,
        description: str,
        target_module: str,
    ) -> Dict[str, Any]:
        if update_level not in (1, 2, 3, 4):
            raise ValueError("update_level must be 1, 2, 3, or 4")
        prop_id = f"UPG-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        # Level 1 & 2 auto-approve after validation; Level 3 & 4 require explicit human approval
        status = "APPROVED" if update_level in (1, 2) else "PENDING"
        with self.store.connect() as conn:
            conn.execute(
                """
                INSERT INTO update_proposals (
                    proposal_id, update_level, title, description, target_module,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (prop_id, update_level, title, description, target_module, status, now, now),
            )
        self.store.emit_event("PROPOSAL_SUBMITTED", "EvolutionEngine", {"proposal_id": prop_id, "level": update_level, "status": status})
        return {"proposal_id": prop_id, "update_level": update_level, "status": status}

    def approve_proposal(self, proposal_id: str, approver: str) -> Dict[str, Any]:
        if not approver or not approver.strip():
            raise ValueError("Human approver identifier is required")
        now = datetime.now(timezone.utc).isoformat()
        with self.store.connect() as conn:
            row = conn.execute(
                "SELECT * FROM update_proposals WHERE proposal_id = ?",
                (proposal_id,),
            ).fetchone()
            if not row:
                raise ValueError(f"Proposal '{proposal_id}' not found")
            digest = hashlib.sha256(f"{proposal_id}|{row['update_level']}|{row['target_module']}|{approver}".encode()).hexdigest()
            conn.execute(
                "UPDATE update_proposals SET status='APPROVED', approver=?, approval_digest=?, updated_at=? WHERE proposal_id=?",
                (approver, digest, now, proposal_id),
            )
        self.store.emit_event("PROPOSAL_APPROVED", "EvolutionEngine", {"proposal_id": proposal_id, "approver": approver})
        return {"proposal_id": proposal_id, "status": "APPROVED", "approver": approver, "approval_digest": digest}

    def apply_upgrade_proposal(
        self,
        proposal_id: str,
        patches: List[UpgradePatch],
        validation_commands: Optional[List[List[str]]] = None,
    ) -> Dict[str, Any]:
        with self.store.connect() as conn:
            row = conn.execute(
                "SELECT * FROM update_proposals WHERE proposal_id = ?",
                (proposal_id,),
            ).fetchone()
            if not row:
                raise ValueError(f"Proposal '{proposal_id}' not found")

        level = int(row["update_level"])
        is_approved = row["status"] == "APPROVED"
        if level in (3, 4) and not is_approved:
            self.store.emit_event("UPGRADE_BLOCKED", "EvolutionEngine", {"proposal_id": proposal_id, "level": level})
            return {
                "status": "BLOCKED_APPROVAL_REQUIRED",
                "proposal_id": proposal_id,
                "update_level": level,
                "reason": f"Level {level} update requires explicit human approval before execution.",
            }

        plan = UpgradePlan(
            plan_id=proposal_id,
            opportunity_id=proposal_id,
            problem_description=row["title"],
            current_implementation=row["target_module"],
            proposed_implementation=row["description"],
            affected_components=[p.target_path for p in patches],
            breaking_change_risk="CRITICAL" if level == 4 else "MEDIUM",
            priority="P0" if level == 4 else "P2",
            implementation_steps=[f"Apply patch to {row['target_module']}"],
        )
        res = self.self_upgrade.execute_and_validate(
            plan=plan,
            patches=patches,
            approved=is_approved,
            critical_approved=(is_approved and level == 4),
            validation_commands=validation_commands,
        )
        now = datetime.now(timezone.utc).isoformat()
        with self.store.connect() as conn:
            conn.execute(
                "UPDATE update_proposals SET status=?, updated_at=? WHERE proposal_id=?",
                (res["status"], now, proposal_id),
            )
        self.store.emit_event("UPGRADE_EXECUTED", "EvolutionEngine", {"proposal_id": proposal_id, "status": res["status"]})
        return res

    def get_source_health(self) -> List[Dict[str, Any]]:
        results = []
        for a in self.adapters:
            if a.last_health:
                results.append({
                    "adapter_name": a.last_health.adapter_name,
                    "url": a.last_health.url,
                    "available": a.last_health.available,
                    "last_checked_at": a.last_health.last_checked_at,
                    "latency_ms": a.last_health.latency_ms,
                    "error": a.last_health.error,
                })
            else:
                results.append({
                    "adapter_name": a.name,
                    "url": a.url,
                    "available": False,
                    "last_checked_at": None,
                    "latency_ms": 0.0,
                    "error": "Not yet scanned",
                })
        return results

    def list_discoveries(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self.store.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM discoveries ORDER BY retrieved_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_proposals(self) -> List[Dict[str, Any]]:
        with self.store.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM update_proposals ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_overview(self) -> Dict[str, Any]:
        health = self.system_intel.generate_health_report()
        discoveries = self.list_discoveries(limit=200)
        gaps = self.gap_detector.list_gaps()
        proposals = self.list_proposals()
        with self.store.connect() as conn:
            scans = [
                dict(r) for r in conn.execute(
                    "SELECT * FROM scan_history ORDER BY completed_at DESC LIMIT 5"
                ).fetchall()
            ]
            know_count = conn.execute("SELECT COUNT(*) FROM knowledge_records").fetchone()[0]
        return {
            "system_health": health.to_dict(),
            "scheduler": self.scheduler.get_status(),
            "sources": self.get_source_health(),
            "counts": {
                "discoveries_total": len(discoveries),
                "verified_discoveries": sum(1 for d in discoveries if d["status"] == "VERIFIED"),
                "unverified_discoveries": sum(1 for d in discoveries if d["status"] == "UNVERIFIED"),
                "gaps_open": sum(1 for g in gaps if g["status"] == "OPEN"),
                "proposals_pending": sum(1 for p in proposals if p["status"] == "PENDING"),
                "knowledge_records": know_count,
            },
            "recent_scans": scans,
            "feedback_metrics": self.feedback.get_metrics(),
        }
