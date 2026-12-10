"""Harness verification bridge validating ledger hash-chains, checkpoints, and tests."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.loop.verification import LoopVerifier, VerificationResult
from src.openclone.runtime.workforce import Ledger


class HarnessVerifier:
    """Verifies ledger integrity and executes real verification commands."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()
        self.loop_verifier = LoopVerifier(self.workspace_root)

    def verify_ledger(self) -> Dict[str, Any]:
        ledger_path = self.workspace_root / ".openclone" / "audit.db"
        if not ledger_path.exists() and (self.workspace_root / ".aisdf" / "audit.db").exists():
            ledger_path = self.workspace_root / ".aisdf" / "audit.db"
        if not ledger_path.exists():
            return {"present": False, "valid": True, "events": 0, "problems": []}
        ledger = Ledger(self.workspace_root)
        try:
            ok, problems, hashed, legacy = ledger.verify_chain()
            return {"present": True, "valid": ok, "events": hashed, "legacy_events": legacy, "problems": problems}
        finally:
            ledger.close()

    def run_verification(self, command: Optional[List[str]] = None, timeout: int = 120) -> VerificationResult:
        return self.loop_verifier.run_command(command=command, timeout=timeout)
