"""Adapt controller actuator commands to the saved human PPO's action scale.

The saved PPO uses 24 actions: [22 muscle actions, Exo_R, Exo_L].
For THIS checkpoint/config, observed rollouts establish:
    PPO exo action 1.0 -> MuJoCo ctrl 0.00
    PPO exo action 0.9 -> MuJoCo ctrl -0.05
So ctrl = 0.5 * (ppo_action - 1). The adapter verifies applied ctrl at
runtime; this mapping must be rechecked if the checkpoint/model changes.
"""
import numpy as np


class ExoActionAdapter:
    PPO_MUSCLE_COUNT = 22
    PPO_EXO_COUNT = 2
    EXO_CTRL_PER_PPO_UNIT = 0.5

    @classmethod
    def to_policy_action(cls, exo_ctrl):
        ctrl = np.asarray(exo_ctrl, dtype=float)
        if ctrl.shape != (2,) or not np.all(np.isfinite(ctrl)):
            raise ValueError("Expected finite MuJoCo commands [right, left]")
        if np.any(ctrl < -0.5) or np.any(ctrl > 0.0):
            raise ValueError("This checkpoint adapter supports ctrl in [-0.5, 0]")
        return 1.0 + ctrl / cls.EXO_CTRL_PER_PPO_UNIT

    @classmethod
    def replace_exo_actions(cls, full_policy_action, exo_ctrl):
        action = np.asarray(full_policy_action, dtype=np.float32).copy()
        if action.shape[-1] != cls.PPO_MUSCLE_COUNT + cls.PPO_EXO_COUNT:
            raise ValueError(f"Expected 24 PPO actions, got shape {action.shape}")
        action[..., 22:24] = cls.to_policy_action(exo_ctrl)
        return action

    @staticmethod
    def assert_applied(desired_ctrl, applied_ctrl, tol=0.005):
        desired = np.asarray(desired_ctrl, dtype=float)
        applied = np.asarray(applied_ctrl, dtype=float)
        if applied.shape != (2,) or not np.allclose(desired, applied, atol=tol, rtol=0):
            raise RuntimeError(
                f"Exo action scale mismatch: desired ctrl={desired}, "
                f"MuJoCo applied ctrl={applied}. Recheck the PPO/model mapping."
            )
