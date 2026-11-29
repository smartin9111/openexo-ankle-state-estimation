"""Differentiable stand-ins of the controllers, used ONLY to train the control-aware P3.

P3 minimises the command error the downstream controller would make when it is fed the network's
estimate instead of the true state:  || f(estimate) - f(truth) ||^2 / peak^2 .
`f` must be differentiable w.r.t. the estimate, so each controller gets a torch twin:

  c1_gait       exact copy of GaitBasedController (soft stance probability instead of the hard label)
  c2_impedance  STATELESS approximation of AdaptiveImpedanceController: its online adaptation is
                frozen at (theta0 = mean true angle at stance onsets of the episode, excursion =
                excursion_init), the rectified spring-damper law and the saturation are kept
  c3_ppo        the trained PPO actor network (frozen) applied to the torch copy of
                PPOObservationBuilder; the stance/swing timers are constants computed from the true
                stance labels, the previous command is the logged command (both detached)

Inputs (all torch, estimates carry gradients):
  theta, omega (B,2,T) [rad, rad/s], p_stance (B,2,T) in [0,1], aux (B,T,8) from tcn_data.
Output: command (B,2,T) in [-peak, 0].
"""
import torch

from src.controllers.ppo_features import ANGLE_SCALE, CLIP, VELOCITY_SCALE


def _leg_major(a):  # aux (B,T,k) -> (B,k,T)
    return a.transpose(1, 2)


class C1Surrogate:
    def __init__(self, peak, velocity_reference=4.0):
        self.peak, self.vref = float(peak), float(velocity_reference)

    def __call__(self, theta, omega, p_stance, aux):
        gain = 0.4 + 0.6 * torch.clamp(omega.abs() / self.vref, 0.0, 1.0)
        return -self.peak * p_stance * gain


class C2Surrogate:
    def __init__(self, peak, excursion=0.20, damping_time=0.03, min_excursion=0.05):
        self.peak = float(peak)
        self.K = self.peak / max(float(excursion), min_excursion)
        self.B = self.K * float(damping_time)

    def __call__(self, theta, omega, p_stance, aux):
        theta0 = _leg_major(aux)[:, 6:8]
        tau = self.K * torch.relu(theta - theta0) + self.B * torch.relu(omega)
        return -torch.clamp(tau, 0.0, self.peak) * p_stance


class C3Surrogate:
    def __init__(self, weights_path, peak):
        from stable_baselines3 import PPO

        model = PPO.load(str(weights_path), device="cpu")
        policy = model.policy
        self.trunk, self.head = policy.mlp_extractor.policy_net, policy.action_net
        for module in (self.trunk, self.head):
            for prm in module.parameters():
                prm.requires_grad_(False)
        self.peak = float(peak)

    def __call__(self, theta, omega, p_stance, aux):
        a = _leg_major(aux)
        stance_age, swing_age, prev = a[:, 0:2], a[:, 2:4], a[:, 4:6]
        obs = torch.cat([
            torch.clamp(theta / ANGLE_SCALE, -CLIP, CLIP),
            torch.clamp(omega / VELOCITY_SCALE, -CLIP, CLIP),
            p_stance, stance_age, swing_age,
            torch.clamp(prev / self.peak, -1.0, 0.0),
        ], dim=1)                                      # (B,12,T)
        flat = obs.transpose(1, 2)                      # (B,T,12)
        action = torch.clamp(self.head(self.trunk(flat)), -1.0, 1.0)  # (B,T,2)
        return (-self.peak * (action + 1.0) / 2.0).transpose(1, 2)


def make_surrogate(controller, peak, c3_weights=None):
    if controller == "c1_gait":
        return C1Surrogate(peak)
    if controller == "c2_impedance":
        return C2Surrogate(peak)
    if controller == "c3_ppo":
        if c3_weights is None:
            raise ValueError("P3 against c3_ppo needs --c3-weights (train C3 first)")
        return C3Surrogate(c3_weights, peak)
    raise KeyError(f"no surrogate for controller {controller!r}")
