from abc import ABC, abstractmethod

from src.common.types import PerceptionState


class BaseController(ABC):

    def reset(self) -> None:
        """Forget all internal state (called by the runner before each episode)."""

    @abstractmethod
    def compute_action(self, state: PerceptionState):
        """
        Convert a PerceptionState into an action
        for the exoskeleton.
        """
        pass
