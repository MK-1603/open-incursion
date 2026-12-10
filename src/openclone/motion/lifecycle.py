"""Animation Lifecycle State Machine preventing conflicting or duplicate animation loops."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List


class AnimationState(str, Enum):
    IDLE = "IDLE"
    TRIGGERED = "TRIGGERED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"
    INTERRUPTED = "INTERRUPTED"
    REVERSED = "REVERSED"
    COMPLETED = "COMPLETED"
    CLEANUP = "CLEANUP"
    FAILED = "FAILED"


ALLOWED_TRANSITIONS: Dict[AnimationState, set] = {
    AnimationState.IDLE: {AnimationState.TRIGGERED},
    AnimationState.TRIGGERED: {AnimationState.RUNNING, AnimationState.CANCELLED, AnimationState.FAILED},
    AnimationState.RUNNING: {
        AnimationState.PAUSED,
        AnimationState.CANCELLED,
        AnimationState.INTERRUPTED,
        AnimationState.REVERSED,
        AnimationState.COMPLETED,
        AnimationState.FAILED,
    },
    AnimationState.PAUSED: {AnimationState.RUNNING, AnimationState.CANCELLED, AnimationState.CLEANUP},
    AnimationState.REVERSED: {AnimationState.COMPLETED, AnimationState.CANCELLED, AnimationState.INTERRUPTED},
    AnimationState.INTERRUPTED: {AnimationState.TRIGGERED, AnimationState.CLEANUP},
    AnimationState.CANCELLED: {AnimationState.CLEANUP},
    AnimationState.COMPLETED: {AnimationState.CLEANUP, AnimationState.TRIGGERED},
    AnimationState.FAILED: {AnimationState.CLEANUP},
    AnimationState.CLEANUP: {AnimationState.IDLE},
}


@dataclass
class AnimationInstance:
    animation_id: str
    preset_name: str
    state: AnimationState = AnimationState.IDLE
    history: List[str] = field(default_factory=lambda: [AnimationState.IDLE.value])


class AnimationLifecycleManager:
    """Manages deterministic animation lifecycles and blocks duplicate active loops."""

    def __init__(self) -> None:
        self._instances: Dict[str, AnimationInstance] = {}

    def register(self, animation_id: str, preset_name: str) -> AnimationInstance:
        if animation_id in self._instances and self._instances[animation_id].state == AnimationState.RUNNING:
            raise RuntimeError(f"Duplicate active animation loop blocked for '{animation_id}'")
        inst = AnimationInstance(animation_id=animation_id, preset_name=preset_name)
        self._instances[animation_id] = inst
        return inst

    def transition(self, animation_id: str, target: AnimationState) -> AnimationInstance:
        inst = self._instances.get(animation_id)
        if not inst:
            raise KeyError(f"Animation '{animation_id}' not registered")
        if target not in ALLOWED_TRANSITIONS[inst.state]:
            raise ValueError(f"Illegal animation transition {inst.state.value} -> {target.value}")
        inst.state = target
        inst.history.append(target.value)
        return inst

    def get(self, animation_id: str) -> Dict[str, Any]:
        inst = self._instances[animation_id]
        return {"animation_id": inst.animation_id, "preset": inst.preset_name, "state": inst.state.value, "history": list(inst.history)}
