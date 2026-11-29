"""Dataset handling shared by the P2 and P3 trainers (datasets come from scripts/generate_p2_dataset.py).

Batches contain BOTH legs of each crop, (batch, leg, channels, time): the two legs share the network
weights and the control-aware losses of P3 need the bilateral state (as the controllers do).
"""
import numpy as np
import torch

from src.perception.tcn_features import ANGLE_SCALE, VELOCITY_SCALE, featurize_sequence
from src.perception.tcn_model import receptive_field

CONTACT_THRESHOLD_N = 10.0
PAD = receptive_field() - 1  # replicate-padding of the episode start, as in streaming inference
AGE_CAP_S = 1.5


def _timers(stance, dt):
    """(n,2) bool -> seconds since stance onset / swing onset, / AGE_CAP_S, like PPOObservationBuilder."""
    n = len(stance)
    stance_age, swing_age = np.zeros((n, 2)), np.zeros((n, 2))
    sa, wa = np.zeros(2), np.zeros(2)
    for t in range(n):
        sa = np.where(stance[t], np.minimum(sa + dt, AGE_CAP_S), 0.0)
        wa = np.where(stance[t], 0.0, np.minimum(wa + dt, AGE_CAP_S))
        stance_age[t], swing_age[t] = sa, wa
    return stance_age / AGE_CAP_S, swing_age / AGE_CAP_S


def _theta0(true_angle, stance):
    """Per-leg mean true ankle angle at stance onsets of the episode (equilibrium angle of C2)."""
    onset = stance & ~np.vstack([np.zeros((1, 2), bool), stance[:-1]])
    out = np.zeros(2)
    for leg in range(2):
        if onset[:, leg].any():
            out[leg] = true_angle[onset[:, leg], leg].mean()
    return out


class Episode:
    """x (n,2,C) features, y (n,2,3) normalised targets, aux for control-aware losses."""

    def __init__(self, x, y, aux):
        self.x, self.y, self.aux = x, y, aux


def load_episodes(paths, min_length=40):
    episodes, dts, sources = [], set(), set()
    for path in paths:
        z = np.load(path, allow_pickle=True)
        dt = round(float(z["dt"]), 6)
        dts.add(dt)
        sources.add(str(z["source"]))
        for e in range(len(z["length"])):
            n = int(z["length"][e])
            if n < min_length:
                continue
            x = featurize_sequence(z["angle"][e, :n], z["force"][e, :n], z["command"][e, :n],
                                   z["latency"][e, :n])
            stance = z["true_force"][e, :n] >= CONTACT_THRESHOLD_N
            y = np.stack([z["true_angle"][e, :n] / ANGLE_SCALE,
                          z["true_velocity"][e, :n] / VELOCITY_SCALE,
                          stance.astype(float)], axis=-1)
            stance_age, swing_age = _timers(stance, dt)
            aux = np.concatenate([
                stance_age, swing_age,                                    # 0:2, 2:4
                np.asarray(z["command"][e, :n], float),                   # 4:6  prev command (raw ctrl)
                np.tile(_theta0(z["true_angle"][e, :n], stance), (n, 1)),  # 6:8  C2 equilibrium angle
            ], axis=1).astype(np.float32)
            episodes.append(Episode(x.astype(np.float32), y.astype(np.float32), aux))
    if len(dts) != 1:
        raise SystemExit(f"datasets have different dt: {dts}")
    if not episodes:
        raise SystemExit(f"no episode with >= {min_length} steps in the dataset: the simulated human fell almost "
                         "immediately. Check the walking policy (--session) and the dataset generation log.")
    return episodes, dts.pop(), sources


def split(episodes, rng, val_fraction=0.15):
    order = rng.permutation(len(episodes))
    n_val = max(1, int(val_fraction * len(episodes)))
    return [episodes[i] for i in order[n_val:]], [episodes[i] for i in order[:n_val]]


def _pad(a):
    return np.concatenate([np.repeat(a[:1], PAD, axis=0), a], axis=0)


def make_batch(episodes, rng, batch, crop):
    """-> x (B,2,C,T), y (B,2,3,T), aux (B,2?,..) see below, mask (B,T). aux is (B,T,8)."""
    xs, ys, auxs, masks = [], [], [], []
    crop = min(crop, min(len(ep.x) for ep in episodes) + PAD)  # every episode must be able to supply a crop
    while len(xs) < batch:
        ep = episodes[rng.integers(len(episodes))]
        xp, yp, ap = _pad(ep.x), _pad(ep.y), _pad(ep.aux)
        start = int(rng.integers(0, len(xp) - crop + 1))
        sl = slice(start, start + crop)
        pos = np.arange(crop)
        masks.append(((pos >= PAD) & (pos + start >= PAD)).astype(np.float32))
        xs.append(xp[sl].transpose(1, 2, 0))   # (2,C,T)
        ys.append(yp[sl].transpose(1, 2, 0))   # (2,3,T)
        auxs.append(ap[sl])                    # (T,8)
    t = lambda a: torch.from_numpy(np.stack(a))  # noqa: E731
    return t(xs), t(ys), t(auxs), t(masks)


def forward_both_legs(model, x):
    """x (B,2,C,T) -> (B,2,3,T); the legs share weights."""
    b, legs, c, t = x.shape
    return model(x.reshape(b * legs, c, t)).reshape(b, legs, -1, t)


@torch.no_grad()
def evaluate(model, episodes):
    model.eval()
    err_a = err_v = 0.0
    hit = n = 0
    for ep in episodes:
        xin = torch.from_numpy(_pad(ep.x).transpose(1, 2, 0))[None]   # (1,2,C,T)
        out = forward_both_legs(model, xin)[0].numpy()[:, :, PAD:]    # (2,3,n)
        yt = _pad(ep.y).transpose(1, 2, 0)[:, :, PAD:]
        err_a += float(np.sum(((out[:, 0] - yt[:, 0]) * ANGLE_SCALE) ** 2))
        err_v += float(np.sum(((out[:, 1] - yt[:, 1]) * VELOCITY_SCALE) ** 2))
        hit += int(np.sum((out[:, 2] > 0) == (yt[:, 2] > 0.5)))
        n += out[:, 0].size
    model.train()
    return {"angle_rmse": float(np.sqrt(err_a / n)), "velocity_rmse": float(np.sqrt(err_v / n)),
            "stance_acc": hit / n}


def perception_loss(out, y, mask):
    """out,y (B,2,3,T); mask (B,T). Huber on angle/velocity (normalised units) + BCE on stance."""
    f = torch.nn.functional
    m = mask[:, None]
    la = f.smooth_l1_loss(out[:, :, 0], y[:, :, 0], reduction="none")
    lv = f.smooth_l1_loss(out[:, :, 1], y[:, :, 1], reduction="none")
    ls = f.binary_cross_entropy_with_logits(out[:, :, 2], y[:, :, 2], reduction="none")
    return ((la + lv + 0.5 * ls) * m).sum() / m.sum().clamp(min=1.0)
