"""Perception factory. The evaluation code only ever sees names + BasePerception."""
from typing import Callable, Dict

from src.perception.base import BasePerception

PERCEPTION_NAMES = ("p1_ekf", "p2_tcn", "p3_aware")
# not part of the default 3x3 matrix; name it explicitly (--perceptions p1_ekf_v2)
EXTRA_PERCEPTION_NAMES = ("p1_ekf_v2",)


def _p1(dt, measurement_std=0.03, **kw):
    from src.perception.bilateral_ekf import BilateralEKFPerception
    return BilateralEKFPerception(dt=dt, measurement_std=measurement_std)


def _p1_v2(dt, measurement_std=0.03, force_noise_std=0.0, **kw):
    from src.perception.bilateral_ekf import ImprovedBilateralEKFPerception
    return ImprovedBilateralEKFPerception(dt=dt, measurement_std=measurement_std, force_noise_std=force_noise_std)


def _p2(dt, model_path=None, **kw):
    from src.perception.tcn import TCNPerception
    return TCNPerception(dt=dt, model_path=model_path)


def _p3(dt, p3_weights=None, **kw):
    """Control-aware TCN. Weights are trained against ONE downstream controller, so the caller
    (the experiment runner) picks the file; this package never looks at controller names."""
    from src.perception.p3_aware import ControlAwarePerception
    if p3_weights is None:
        raise ValueError("p3_aware needs p3_weights=<path to a checkpoint from scripts/train_p3.py>")
    return ControlAwarePerception(dt=dt, model_path=p3_weights)


_FACTORIES: Dict[str, Callable[..., BasePerception]] = {"p1_ekf": _p1, "p1_ekf_v2": _p1_v2, "p2_tcn": _p2, "p3_aware": _p3}


def make_perception(name: str, dt: float, **kwargs) -> BasePerception:
    """kwargs: measurement_std (P1), model_path (P2), p3_weights (P3); unused ones are ignored."""
    if name not in _FACTORIES:
        raise KeyError(f"unknown perception {name!r}; choose from {sorted(_FACTORIES)}")
    return _FACTORIES[name](dt=dt, **kwargs)
