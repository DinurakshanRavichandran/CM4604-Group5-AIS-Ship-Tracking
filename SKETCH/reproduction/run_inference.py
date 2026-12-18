"""Seeded example forecasts with all NKP variants overlaid.

For N test windows, saves
  results/examples/example_<i>.png   input, truth and each variant's forecast
  results/examples/example_<i>.html  interactive map of the SKETCH forecast
                                      (authors' draw_single_traj_route)

Usage:  python reproduction/run_inference.py [--n 6]
"""
import argparse
import random
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

import common as C  # noqa: E402
from utils.earth_computation import rad_to_deg  # noqa: E402
from utils.visualization import draw_single_traj_route  # noqa: E402

COLORS = {"sketch": "red", "random_nkp": "orange", "wrong_nkp": "purple", "oracle_endpoint": "black"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    args = ap.parse_args()

    C.seed_everything()
    test_dl, _ = C.public_windows(batch_size=1)
    test_set = test_dl.dataset
    idxs = random.Random(C.SEED).sample(range(len(test_set)), min(args.n, len(test_set)))

    batch = {k: torch.stack([test_set[i][k] for i in idxs]) for k in ("input_ids", "output_ids")}
    history, future = C.split_batch(batch)

    preds = {}
    for v in C.VARIANTS:
        C.seed_everything()
        model = C.build_model(v)
        preds[v] = C.rollout(model, history, future)
        del model
        torch.cuda.empty_cache()

    out = C.results_dir("examples")
    for b in range(len(idxs)):
        hist = rad_to_deg(history[b, :, :2]).cpu()
        true = rad_to_deg(future[b]).cpu()
        fig, ax = plt.subplots(figsize=(8, 5.5))
        ax.scatter(hist[:, 1], hist[:, 0], s=6, c="tab:blue", label="Input (24 h)")
        ax.scatter(true[:, 1], true[:, 0], s=6, c="tab:green", label="Truth (12 h)")
        for v, p in preds.items():
            p = rad_to_deg(p[b]).cpu()
            fde = C.haversine_km(preds[v][b, -1], future[b, -1]).item()
            ax.plot(p[:, 1], p[:, 0], "--", c=COLORS[v], lw=1.5, label=f"{C.LABELS[v]} (12 h err {fde:.1f} km)")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.set_title(f"SKETCH example {b + 1} (test window {idxs[b]})")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / f"example_{b + 1}.png", dpi=200)
        plt.close(fig)

        # Interactive map, same format as the authors' inference script
        t0, dt = datetime(2022, 1, 1), timedelta(minutes=5)
        sk = rad_to_deg(preds["sketch"][b]).cpu()
        rows = [{"lat": hist[i, 0].item(), "lon": hist[i, 1].item(), "postime": t0 + i * dt, "type": 0, "mmsi": idxs[b]}
                for i in range(len(hist))]
        rows += [{"lat": sk[i, 0].item(), "lon": sk[i, 1].item(), "postime": t0 + (len(hist) + i) * dt, "type": 1,
                  "mmsi": idxs[b]} for i in range(len(sk))]
        rows += [{"lat": true[i, 0].item(), "lon": true[i, 1].item(), "postime": t0 + (len(hist) + i) * dt, "type": 2,
                  "mmsi": idxs[b]} for i in range(len(true))]
        draw_single_traj_route(pd.DataFrame(rows), str(out / f"example_{b + 1}.html"))
    print(f"saved {len(idxs)} examples to {out}")


if __name__ == "__main__":
    main()
