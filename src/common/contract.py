"""The ONLY thing perception and control share: the PerceptionState contract.

Every perception module must emit, and every controller may rely on:

    joint_positions   float array (2,)  [right, left] ankle angle  [rad], finite
    joint_velocities  float array (2,)  [right, left] ankle velocity [rad/s], finite
    foot_contacts     bool  array (2,)  [right, left] True = stance
    gait_phase        tuple of 2 labels, each "stance" or "swing"
    muscle_activations  optional, may be None

`validate_state` is used by the evaluation runner and by the cross-matrix unit
tests, so a perception module that breaks the contract fails loudly and
immediately instead of silently corrupting one controller's behaviour.
"""
import numpy as np

from src.common.types import PerceptionState

STANCE = "stance"
SWING = "swing"
LABELS = (STANCE, SWING)


def validate_state(state: PerceptionState) -> PerceptionState:
    for name in ("joint_positions", "joint_velocities"):
        value = np.asarray(getattr(state, name), dtype=float)
        if value.shape != (2,):
            raise ValueError(f"PerceptionState.{name} must have shape (2,), got {value.shape}")
        if not np.all(np.isfinite(value)):
            raise ValueError(f"PerceptionState.{name} must be finite, got {value}")
    contacts = np.asarray(state.foot_contacts)
    if contacts.shape != (2,):
        raise ValueError(f"PerceptionState.foot_contacts must have shape (2,), got {contacts.shape}")
    phase = state.gait_phase
    if not isinstance(phase, (tuple, list)) or len(phase) != 2 or any(p not in LABELS for p in phase):
        raise ValueError(f"PerceptionState.gait_phase must be two of {LABELS}, got {phase!r}")
    return state


def labels_from_contacts(contacts) -> tuple:
    """Single place that turns boolean stance flags into the gait_phase labels."""
    return tuple(STANCE if bool(c) else SWING for c in np.asarray(contacts))
