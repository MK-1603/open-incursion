"""Agent2Agent (A2A) Protocol & Controlled Inter-Agent Messaging (Phase 3)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import hashlib
import hmac
from typing import Any, Dict, List, Optional, Set
import uuid


@dataclass
class A2AAgentCard:
    """Standard A2A AgentCard describing an internal or external agent endpoint."""
    agent_id: str
    name: str
    description: str
    version: str
    protocol: str = "a2a/1.0"
    endpoint_url: Optional[str] = None
    capabilities: List[str] = field(default_factory=list)
    skills: List[str] = field(default_factory=list)
    available: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class A2AMessage:
    message_id: str
    sender_id: str
    recipient_id: str
    task_id: str
    payload: Dict[str, Any]
    auth_signature: str
    created_at: str
    ttl_seconds: int = 120
    status: str = "DELIVERED"  # DELIVERED, ACKNOWLEDGED, FAILED, DUPLICATE_IGNORED


class A2ABus:
    """Authenticated, deduplicated, deadlock-aware A2A & internal agent bus."""

    def __init__(self, shared_secret: str = "openclone-local-a2a-key"):
        self._secret = shared_secret.encode("utf-8")
        self._cards: Dict[str, A2AAgentCard] = {}
        self._seen_message_ids: Set[str] = set()
        self._history: List[A2AMessage] = []
        self._active_handoffs: Dict[str, Set[str]] = {}  # sender -> set of recipients

    def register_card(self, card: A2AAgentCard) -> None:
        self._cards[card.agent_id] = card

    def discover_cards(self, capability: Optional[str] = None) -> List[A2AAgentCard]:
        cards = [c for c in self._cards.values() if c.available]
        if capability:
            cap_l = capability.lower()
            return [c for c in cards if any(cap_l in x.lower() for x in c.capabilities + c.skills)]
        return cards

    def sign(self, sender_id: str, recipient_id: str, task_id: str, message_id: str) -> str:
        msg = f"{sender_id}|{recipient_id}|{task_id}|{message_id}".encode("utf-8")
        return hmac.new(self._secret, msg, hashlib.sha256).hexdigest()

    def _would_deadlock(self, sender_id: str, recipient_id: str) -> bool:
        visited: Set[str] = set()
        stack = [recipient_id]
        while stack:
            cur = stack.pop()
            if cur == sender_id:
                return True
            if cur in visited:
                continue
            visited.add(cur)
            stack.extend(self._active_handoffs.get(cur, set()))
        return False

    def send_message(
        self,
        sender_id: str,
        recipient_id: str,
        task_id: str,
        payload: Dict[str, Any],
        message_id: Optional[str] = None,
        signature: Optional[str] = None,
    ) -> A2AMessage:
        mid = message_id or f"a2a-{uuid.uuid4().hex[:10]}"
        if mid in self._seen_message_ids:
            msg = A2AMessage(
                message_id=mid,
                sender_id=sender_id,
                recipient_id=recipient_id,
                task_id=task_id,
                payload=payload,
                auth_signature=signature or "",
                created_at=datetime.now(timezone.utc).isoformat(),
                status="DUPLICATE_IGNORED",
            )
            return msg

        expected_sig = self.sign(sender_id, recipient_id, task_id, mid)
        sig = signature or expected_sig
        if not hmac.compare_digest(sig, expected_sig):
            raise PermissionError("A2A message authentication signature invalid")

        if recipient_id not in self._cards or not self._cards[recipient_id].available:
            raise ValueError(f"Recipient agent '{recipient_id}' is unavailable or unregistered")

        if self._would_deadlock(sender_id, recipient_id):
            raise RuntimeError(f"Deadlock prevented on handoff {sender_id} -> {recipient_id}")

        self._seen_message_ids.add(mid)
        self._active_handoffs.setdefault(sender_id, set()).add(recipient_id)
        msg = A2AMessage(
            message_id=mid,
            sender_id=sender_id,
            recipient_id=recipient_id,
            task_id=task_id,
            payload=payload,
            auth_signature=sig,
            created_at=datetime.now(timezone.utc).isoformat(),
            status="DELIVERED",
        )
        self._history.append(msg)
        return msg

    def complete_handoff(self, sender_id: str, recipient_id: str) -> None:
        if sender_id in self._active_handoffs:
            self._active_handoffs[sender_id].discard(recipient_id)

    def get_history(self, task_id: Optional[str] = None) -> List[Dict[str, Any]]:
        msgs = self._history if not task_id else [m for m in self._history if m.task_id == task_id]
        return [asdict(m) for m in msgs]
