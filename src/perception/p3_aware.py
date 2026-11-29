"""P3: control-aware learned perception.

Same causal TCN and same inference code as P2 (src/perception/tcn.py), but the weights come from
scripts/train_p3.py: they were trained so that the estimate gives the *downstream controller* the right
command (through a differentiable copy of that controller, src/training/surrogates.py), and the network
has learnable gates on the sensor groups that show which sensor information that controller needs.

At run time P3 knows nothing about controllers: it only loads a weight file. Which file belongs to which
controller is decided by the experiment runner (one file per controller, p3_<controller>.pt).
"""
from pathlib import Path

from src.perception.tcn import TCNPerception


class ControlAwarePerception(TCNPerception):
    def __init__(self, dt: float = 1.0 / 30.0, model_path=None, stance_threshold: float = 0.5):
        if model_path is None:
            raise ValueError("P3 needs a weight file from scripts/train_p3.py (p3_<controller>.pt)")
        if not Path(model_path).exists():
            raise FileNotFoundError(f"P3 weights not found: {model_path} (train them with scripts/train_p3.py)")
        super().__init__(dt=dt, model_path=model_path, stance_threshold=stance_threshold, kind="control_aware")

    @property
    def trained_for(self):
        """Name of the controller these weights were trained against (information only)."""
        return self.meta.get("controller")

    def gates(self) -> dict:
        """Learned gate per sensor group: 1 = the information is used, 0 = switched off."""
        return dict(self.meta.get("gates", {}))
