"""Reference conditions for the matrix. These are NOT candidate methods.

OraclePerception reads simulator ground truth, so it is an upper bound
("perfect state estimation") and lives here in `evaluation`, never in
`src/perception`, to keep privileged information out of the perception package.
"""
import numpy as np

from src.common.contract import labels_from_contacts
from src.common.types import PerceptionState
from src.perception.base import BasePerception


class OraclePerception(BasePerception):
    def __init__(self, env, contact_threshold: float = 10.0):
        self._truth = env.ground_truth_for_logging_only
        self.contact_threshold = float(contact_threshold)

    def process(self, observation) -> PerceptionState:
        truth = self._truth()
        contacts = np.asarray(truth["true_foot_force"], dtype=float) >= self.contact_threshold
        return PerceptionState(
            joint_positions=np.asarray(truth["true_angle"], dtype=float).copy(),
            joint_velocities=np.asarray(truth["true_velocity"], dtype=float).copy(),
            muscle_activations=None,
            foot_contacts=contacts,
            gait_phase=labels_from_contacts(contacts),
        )
