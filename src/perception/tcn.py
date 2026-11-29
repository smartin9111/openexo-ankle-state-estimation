"""P2: learned temporal state estimation with a causal TCN.

Input : SensorObservation only (same contract as every other perception).
Output: PerceptionState (angle, velocity, stance labels for both legs).
The network sees a sliding window of the last WINDOW sensor feature vectors and
is trained to output the *current* true ankle angle, velocity and stance, so it
can learn to compensate delay and bridge dropouts. It knows nothing about any
controller. Weights come from scripts/train_p2.py.
"""
import warnings
from pathlib import Path

import numpy as np

from src.common.contract import labels_from_contacts
from src.common.sensors import SensorObservation
from src.common.types import PerceptionState
from src.perception.base import BasePerception
from src.perception.tcn_features import N_FEATURES, FeatureStream

DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "data" / "p2_tcn.pt"
WINDOW = 64  # >= receptive field of the default network (63 steps)


class TCNPerception(BasePerception):
    def __init__(self, dt: float = 1.0 / 30.0, model_path=None, stance_threshold: float = 0.5,
                 kind: str = "plain"):
        import torch  # deferred so the numpy-only parts of the project need no torch

        from src.perception.tcn_model import load_checkpoint, receptive_field

        self._torch = torch
        path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        if not path.exists():
            raise FileNotFoundError(
                f"P2 weights not found: {path}. Train them with scripts/train_p2.py "
                "(see README, 'P2: TCN perception')."
            )
        self.model, self.meta = load_checkpoint(path)
        torch.set_num_threads(1)
        found_kind = self.meta.get("kind", "plain")
        if found_kind != kind:
            raise ValueError(f"{path} holds a '{found_kind}' TCN but a '{kind}' one was requested "
                             "(P2 = plain, P3 = control_aware)")
        trained_dt = self.meta.get("dt")
        if trained_dt is not None and abs(float(trained_dt) - float(dt)) > 1e-6:
            warnings.warn(f"P2 was trained at dt={trained_dt:.4f}s but is used at dt={dt:.4f}s")
        if self.meta.get("trained_on") != "sim":
            warnings.warn(
                f"P2 weights were trained on '{self.meta.get('trained_on')}', not on policy "
                "rollouts of the real simulation; retrain with scripts/generate_p2_dataset.py "
                "--source sim before reporting results.", stacklevel=2)
        cfg = self.model.config
        assert cfg["in_channels"] == N_FEATURES
        self.window = max(WINDOW, receptive_field(cfg["dilations"], cfg["kernel"]))
        self.dt = float(dt)
        self.stance_threshold = float(stance_threshold)
        self.reset()

    def reset(self):
        self.stream = FeatureStream()
        self.buffer = np.zeros((0, 2, N_FEATURES))

    def process(self, observation: SensorObservation) -> PerceptionState:
        from src.perception.tcn_model import decode

        feat = self.stream.step(
            observation.ankle_angle, observation.foot_force, observation.previous_exo_command,
            latency=observation.time - observation.sample_time)
        self.buffer = np.concatenate([self.buffer, feat[None]], axis=0)[-self.window:]
        window = self.buffer
        if len(window) < self.window:  # start-up: left-pad with the first sample
            pad = np.repeat(window[:1], self.window - len(window), axis=0)
            window = np.concatenate([pad, window], axis=0)
        x = self._torch.from_numpy(window.transpose(1, 2, 0).astype(np.float32))  # (2, C, W)
        with self._torch.no_grad():
            out = self.model(x)[:, :, -1].numpy()  # (2 legs, 3)
        angle, velocity, p_stance = decode(out)
        contacts = p_stance >= self.stance_threshold
        return PerceptionState(
            joint_positions=np.asarray(angle, dtype=float),
            joint_velocities=np.asarray(velocity, dtype=float),
            muscle_activations=None,
            foot_contacts=contacts,
            gait_phase=labels_from_contacts(contacts),
        )
