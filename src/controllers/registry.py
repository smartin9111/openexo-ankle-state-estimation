"""Controller factory. The evaluation code only ever sees names + BaseController."""
from typing import Callable, Dict

from src.controllers.base import BaseController

CONTROLLER_NAMES = ("c0_zero", "c1_gait", "c2_impedance", "c3_ppo")


def _c0(**kw):
    from src.controllers.zero import ZeroController
    return ZeroController()


def _c1(peak_exo_ctrl=0.05, **kw):
    from src.controllers.gait_based import GaitBasedController
    return GaitBasedController(peak_exo_ctrl=peak_exo_ctrl)


def _c2(peak_exo_ctrl=0.05, dt=1.0 / 30.0, **kw):
    from src.controllers.impedance import AdaptiveImpedanceController
    return AdaptiveImpedanceController(peak_exo_ctrl=peak_exo_ctrl, dt=dt)


def _c3(peak_exo_ctrl=0.05, dt=1.0 / 30.0, c3_weights=None, **kw):
    from src.controllers.ppo import PPOController
    if c3_weights is None:
        raise ValueError("c3_ppo needs c3_weights=<path to the trained PPO .zip>")
    return PPOController(c3_weights, peak_exo_ctrl=peak_exo_ctrl, dt=dt)


_FACTORIES: Dict[str, Callable[..., BaseController]] = {
    "c0_zero": _c0, "c1_gait": _c1, "c2_impedance": _c2, "c3_ppo": _c3,
}


def make_controller(name: str, **kwargs) -> BaseController:
    """kwargs: peak_exo_ctrl, dt, c3_weights (unused ones are ignored)."""
    if name not in _FACTORIES:
        raise KeyError(f"unknown controller {name!r}; choose from {sorted(_FACTORIES)}")
    return _FACTORIES[name](**kwargs)
