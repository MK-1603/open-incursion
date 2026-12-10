"""Harness Engineering context window and token budget manager."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class ContextSlice:
    """Scoped context unit tracked against harness context limits."""
    slice_id: str
    category: str  # "task", "agent", "memory", "history"
    content: str
    tokens: int
    pinned: bool = False


class ContextManager:
    """Tracks context utilization and prevents unbounded history accumulation."""

    def __init__(self, max_context_tokens: int = 32_000):
        self.max_context_tokens = max(512, max_context_tokens)
        self._slices: List[ContextSlice] = []
        self.memory_references: List[str] = []

    @staticmethod
    def estimate_tokens(text: str) -> int:
        if not text:
            return 0
        return max(1, (len(text) + 3) // 4)

    @property
    def used_tokens(self) -> int:
        return sum(s.tokens for s in self._slices)

    @property
    def utilization_ratio(self) -> float:
        return min(1.0, self.used_tokens / self.max_context_tokens)

    def add_slice(self, slice_id: str, category: str, content: str, pinned: bool = False) -> ContextSlice:
        tokens = self.estimate_tokens(content)
        item = ContextSlice(slice_id=slice_id, category=category, content=content, tokens=tokens, pinned=pinned)
        self._slices.append(item)
        self._prune_to_budget()
        return item

    def add_memory_ref(self, ref_id: str) -> None:
        if ref_id not in self.memory_references:
            self.memory_references.append(ref_id)

    def _prune_to_budget(self) -> None:
        """Evict oldest unpinned slices whenever context budget would be exceeded."""
        while self.used_tokens > self.max_context_tokens:
            evict_idx = next((idx for idx, s in enumerate(self._slices) if not s.pinned), None)
            if evict_idx is None:
                break
            self._slices.pop(evict_idx)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "max_context_tokens": self.max_context_tokens,
            "used_tokens": self.used_tokens,
            "utilization_ratio": round(self.utilization_ratio, 4),
            "active_slices": len(self._slices),
            "memory_references": list(self.memory_references),
        }
