"""Small causal temporal convolutional network (needs torch)."""
from pathlib import Path

import numpy as np
import torch
from torch import nn

from src.perception.tcn_features import ANGLE_SCALE, FEATURE_GROUPS, N_FEATURES, VELOCITY_SCALE

DEFAULT_DILATIONS = (1, 2, 4, 8, 16)
DEFAULT_KERNEL = 3
N_OUTPUTS = 3  # angle, velocity, stance logit


def receptive_field(dilations=DEFAULT_DILATIONS, kernel=DEFAULT_KERNEL) -> int:
    return 1 + (kernel - 1) * int(sum(dilations))


class _Block(nn.Module):
    def __init__(self, channels, kernel, dilation):
        super().__init__()
        self.pad = (kernel - 1) * dilation
        self.conv = nn.Conv1d(channels, channels, kernel, dilation=dilation)
        self.act = nn.ReLU()

    def forward(self, x):
        y = self.conv(nn.functional.pad(x, (self.pad, 0)))  # left padding only = causal
        return self.act(y) + x


class TCN(nn.Module):
    def __init__(self, in_channels=N_FEATURES, hidden=32,
                 dilations=DEFAULT_DILATIONS, kernel=DEFAULT_KERNEL):
        super().__init__()
        self.config = dict(in_channels=in_channels, hidden=hidden,
                           dilations=tuple(dilations), kernel=kernel)
        self.inp = nn.Conv1d(in_channels, hidden, 1)
        self.blocks = nn.Sequential(*[_Block(hidden, kernel, d) for d in dilations])
        self.head = nn.Conv1d(hidden, N_OUTPUTS, 1)

    def forward(self, x):
        """x: (batch, channels, time) -> (batch, 3, time) in normalised units."""
        return self.head(self.blocks(self.inp(x)))


class GatedTCN(TCN):
    """Same network as P2 plus one learnable gate per input-feature group (P3).

    gate = sigmoid(logit) multiplies all channels of a group (ankle encoder, own foot force,
    contralateral foot force, exo command). Training adds an L1 penalty on the gates, so the
    gates measure which simulated sensor information the downstream controller actually needs.
    At inference the gates are just fixed per-channel scale factors, so the perception code is
    identical to P2.
    """

    def __init__(self, in_channels=N_FEATURES, hidden=32, dilations=DEFAULT_DILATIONS,
                 kernel=DEFAULT_KERNEL, gate_init=3.0):
        super().__init__(in_channels, hidden, dilations, kernel)
        self.config["gated"] = True
        self.gate_logits = nn.Parameter(torch.full((len(FEATURE_GROUPS),), float(gate_init)))
        index = torch.full((in_channels,), -1, dtype=torch.long)
        for g, channels in enumerate(FEATURE_GROUPS.values()):
            for c in channels:
                index[c] = g
        self.register_buffer("group_index", index)

    def gates(self):
        return torch.sigmoid(self.gate_logits)

    def forward(self, x):
        gate = torch.cat([self.gates(), self.gates().new_ones(1)])[self.group_index]  # -1 -> ungated
        return super().forward(x * gate.view(1, -1, 1))

    def gate_values(self) -> dict:
        return {name: float(v) for name, v in zip(FEATURE_GROUPS, self.gates().detach().cpu().numpy())}


def save_checkpoint(model: TCN, path, meta: dict):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": model.state_dict(), "config": model.config, "meta": meta}, str(path))


def load_checkpoint(path, device="cpu"):
    blob = torch.load(str(path), map_location=device, weights_only=False)
    config = dict(blob["config"])
    gated = config.pop("gated", False)
    model = (GatedTCN if gated else TCN)(**config)
    model.load_state_dict(blob["state_dict"])
    model.eval()
    return model, blob.get("meta", {})


def decode(output: np.ndarray):
    """(.., 3) normalised network output -> angle [rad], velocity [rad/s], stance prob."""
    angle = output[..., 0] * ANGLE_SCALE
    velocity = output[..., 1] * VELOCITY_SCALE
    stance_probability = 1.0 / (1.0 + np.exp(-output[..., 2]))
    return angle, velocity, stance_probability
