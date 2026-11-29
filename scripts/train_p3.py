"""Train the control-aware perception P3 against ONE downstream controller.

  python scripts/train_p3.py --controller c1_gait --data data/p2_dataset_sim.npz --out weights/p3_c1_gait.pt
  python scripts/train_p3.py --controller c3_ppo --c3-weights weights/c3_ppo.zip --data ... --out weights/p3_c3_ppo.pt

Same network, data, optimiser and number of steps as scripts/train_p2.py (a fair comparison); the only
differences are (1) the loss gets a term  w_ctrl * mean((f(estimate) - f(truth))^2) / peak^2  through a
differentiable copy f of the controller (src/training/surrogates.py) and (2) learnable gates on the
sensor-feature groups with an L1 penalty, which show which simulated sensor information the controller needs.
The ordinary estimation loss stays in with weight w_perc (keeps estimates physically meaningful).
"""
import argparse
import time

import numpy as np
import torch

from src.perception.tcn_features import N_FEATURES
from src.perception.tcn_model import GatedTCN, receptive_field, save_checkpoint
from src.training import tcn_data as D
from src.training.surrogates import make_surrogate


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--controller", required=True, choices=("c1_gait", "c2_impedance", "c3_ppo"))
    p.add_argument("--c3-weights", default=None)
    p.add_argument("--data", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--peak", type=float, default=0.05, help="must equal the peak used in the matrix")
    p.add_argument("--steps", type=int, default=4000)
    p.add_argument("--batch", type=int, default=32, help="crops per batch (each has both legs)")
    p.add_argument("--crop", type=int, default=128)
    p.add_argument("--lr", type=float, default=2e-3)
    p.add_argument("--hidden", type=int, default=32)
    p.add_argument("--gate-lr-mult", type=float, default=10.0, help="gates learn faster than the weights")
    p.add_argument("--w-ctrl", type=float, default=1.0)
    p.add_argument("--w-perc", type=float, default=0.3)
    p.add_argument("--w-gate", type=float, default=0.02, help="L1 penalty on the mean gate")
    p.add_argument("--min-length", type=int, default=40, help="drop dataset episodes shorter than this (falls)")
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()

    torch.manual_seed(a.seed)
    torch.set_num_threads(2)
    rng = np.random.default_rng(a.seed)
    episodes, dt, sources = D.load_episodes(a.data, a.min_length)
    train, val = D.split(episodes, rng)
    print(f"{len(train)} train / {len(val)} val episodes, dt={dt}, sources={sorted(sources)}, controller={a.controller}")

    surrogate = make_surrogate(a.controller, a.peak, a.c3_weights)
    model = GatedTCN(in_channels=N_FEATURES, hidden=a.hidden)
    gate_params = [model.gate_logits]
    other = [q for n, q in model.named_parameters() if n != "gate_logits"]
    opt = torch.optim.Adam([{"params": other, "lr": a.lr}, {"params": gate_params, "lr": a.lr * a.gate_lr_mult}])
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=a.steps)
    t0 = time.time()
    for step in range(1, a.steps + 1):
        x, y, aux, mask = D.make_batch(train, rng, a.batch, a.crop)
        out = D.forward_both_legs(model, x)
        theta, omega = out[:, :, 0] * D.ANGLE_SCALE, out[:, :, 1] * D.VELOCITY_SCALE
        est = surrogate(theta, omega, torch.sigmoid(out[:, :, 2]), aux)
        with torch.no_grad():
            ref = surrogate(y[:, :, 0] * D.ANGLE_SCALE, y[:, :, 1] * D.VELOCITY_SCALE, y[:, :, 2], aux)
        m = mask[:, None]
        ctrl = (((est - ref) / a.peak) ** 2 * m).sum() / (2 * mask.sum()).clamp(min=1.0)
        perc = D.perception_loss(out, y, mask)
        gate = model.gates().mean()
        loss = a.w_ctrl * ctrl + a.w_perc * perc + a.w_gate * gate
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 500 == 0 or step == a.steps:
            v = D.evaluate(model, val)
            g = " ".join(f"{k}={x:.2f}" for k, x in model.gate_values().items())
            print(f"step {step}/{a.steps} ctrl {ctrl.item():.4f} perc {perc.item():.4f} | val angle "
                  f"{v['angle_rmse']:.4f} rad vel {v['velocity_rmse']:.3f} stance {v['stance_acc']:.3f} | "
                  f"gates {g} ({time.time() - t0:.0f}s)", flush=True)
    final = D.evaluate(model, val)
    save_checkpoint(model, a.out, {
        "kind": "control_aware", "controller": a.controller, "peak": a.peak, "dt": dt,
        "trained_on": "sim" if sources == {"sim"} else "reference_proxy", "sources": sorted(sources),
        "val": final, "gates": model.gate_values(), "steps": a.steps, "episodes": len(episodes),
        "seed": a.seed, "receptive_field": receptive_field(), "c3_weights": a.c3_weights,
        "loss_weights": {"ctrl": a.w_ctrl, "perc": a.w_perc, "gate": a.w_gate},
    })
    print(f"saved {a.out} gates={model.gate_values()} val={final}")


if __name__ == "__main__":
    main()
