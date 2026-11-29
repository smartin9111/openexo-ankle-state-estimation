from abc import ABC, abstractmethod

from src.common.types import PerceptionState


class BasePerception(ABC):

    def reset(self) -> None:
        """Forget all internal state (called by the runner before each episode)."""

    @abstractmethod
    def process(self, observation) -> PerceptionState:
        """
        Convert a raw environment observation
        into a standardized PerceptionState.
        """
        pass
