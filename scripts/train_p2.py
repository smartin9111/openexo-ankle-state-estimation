"""Train the P2 TCN perception on a dataset from scripts/generate_p2_dataset.py.

  python scripts/train_p2.py --data data/p2_dataset_sim.npz --out data/p2_tcn.pt

Valid-for-results weights come from `--source sim` data. Weights trained on the
reference-replay proxy are marked as such in the checkpoint and trigger a warning
when loaded.
"""
import argparse
import time

import numpy as np
import torch

from src.perception.tcn_features import N_FEATURES
from src.perception.tcn_model import TCN, receptive_field, save_checkpoint
from src.training import tcn_data as D


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", nargs="+", required=True)
    p.add_argument("--out", default="data/p2_tcn.pt")
    p.add_argument("--steps", type=int, default=4000, help="optimizer steps")
    p.add_argument("--batch", type=int, default=32, help="crops per batch (each has both legs)")
    p.add_argument("--crop", type=int, default=128)
    p.add_argument("--lr", type=float, default=2e-3)
    p.add_argument("--hidden", type=int, default=32)
    p.add_argument("--min-length", type=int, default=40, help="drop dataset episodes shorter than this (falls)")
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args()

    torch.manual_seed(args.seed)
    torch.set_num_threads(2)
    rng = np.random.default_rng(args.seed)
    episodes, dt, sources = D.load_episodes(args.data, args.min_length)
    train, val = D.split(episodes, rng)
    print(f"{len(train)} train / {len(val)} val episodes, dt={dt}, sources={sorted(sources)}")

    model = TCN(in_channels=N_FEATURES, hidden=args.hidden)
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.steps)
    t0 = time.time()
    for step in range(1, args.steps + 1):
        x, y, _, m = D.make_batch(train, rng, args.batch, args.crop)
        loss = D.perception_loss(D.forward_both_legs(model, x), y, m)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % 500 == 0 or step == args.steps:
            v = D.evaluate(model, val)
            print(f"step {step}/{args.steps} loss {loss.item():.4f} | val angle {v['angle_rmse']:.4f} rad "
                  f"vel {v['velocity_rmse']:.3f} rad/s stance {v['stance_acc']:.3f} ({time.time() - t0:.0f}s)",
                  flush=True)
    final = D.evaluate(model, val)
    trained_on = "sim" if sources == {"sim"} else "reference_proxy"
    save_checkpoint(model, args.out, {
        "kind": "plain", "dt": dt, "trained_on": trained_on, "sources": sorted(sources), "val": final,
        "steps": args.steps, "episodes": len(episodes), "seed": args.seed,
        "receptive_field": receptive_field(), "note": "P2 TCN; features in src/perception/tcn_features.py",
    })
    print(f"saved {args.out} (trained_on={trained_on}) val={final}")


if __name__ == "__main__":
    main()
