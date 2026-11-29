"""C0: exoskeleton switched off. Reference for 'how much does assistance help at all'."""
import numpy as np

from src.common.types import PerceptionState
from src.controllers.base import BaseController


class ZeroController(BaseController):
    def compute_action(self, state: PerceptionState) -> np.ndarray:
        return np.zeros(2)
