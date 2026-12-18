"""Horizon-wise error and Next-Key-Point ablation for SKETCH.

Runs every variant on the same public windows (24 h in, 12 h out) and writes:
  results/summary.csv          overall metrics per variant (incl. the authors' metrics)
  results/horizon_errors.csv   error at 1 h ... 12 h per variant
  results/horizon_error.png    error vs. horizon plot

Usage:  python reproduction/horizon_ablation.py [--variants sketch random_nkp ...]
"""
import argparse
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from tqdm import tqdm  # noqa: E402

import common as C  # noqa: E402
from utils.earth_computation import rad_to_deg  # noqa: E402
from utils.metrics import frechet_distance, curvature_calculation  # noqa: E402

HOURS = list(range(1, 13))


def evaluate(variant, loaders):
    C.seed_everything()
    model = C.build_model(variant)
    n = 0
    sums = {"mse_rad2": 0.0, "frechet_deg": 0.0, "curv_mse": 0.0, "ade_km": 0.0, "fde_km": 0.0}
    hour_km = {h: 0.0 for h in HOURS}       # point error at exactly h hours
    hour_fre = {h: 0.0 for h in HOURS}      # Frechet over the first h hours (authors' horizon_wise.py)
    rows = []

    t0 = time.time()
    for split, dl in loaders:
        for batch in tqdm(dl, desc=f"{variant} [{split}]"):
            history, future = C.split_batch(batch)
            pred = C.rollout(model, history, future)                  # [B, 144, 2] rad
            B = pred.shape[0]
            n += B

            # Authors' metrics, computed as in evaluate_final_dataloader_public.py
            sums["mse_rad2"] += ((pred - future) ** 2).sum(dim=2).mean(dim=1).sum().item()
            sums["frechet_deg"] += frechet_distance(rad_to_deg(pred), rad_to_deg(future)).sum().item()
            sums["curv_mse"] += ((curvature_calculation(pred) - curvature_calculation(future)) ** 2
                                 ).reshape(B, -1).mean(dim=1).sum().item()

            # Distance metrics in km (comparable with TrAISformer's 1-3 h errors)
            err_km = C.haversine_km(pred, future)                    # [B, 144]
            sums["ade_km"] += err_km.mean(dim=1).sum().item()
            sums["fde_km"] += err_km[:, -1].sum().item()
            for h in HOURS:
                k = h * C.STEPS_PER_HOUR
                hour_km[h] += err_km[:, k - 1].sum().item()
                hour_fre[h] += frechet_distance(rad_to_deg(pred[:, :k]), rad_to_deg(future[:, :k])
                                                ).reshape(-1).sum().item()
            for e in err_km[:, -1].tolist():
                rows.append({"variant": variant, "split": split, "fde_km": e})

    summary = {"variant": variant, "label": C.LABELS[variant], "windows": n,
               **{k: v / n for k, v in sums.items()}, "seconds": round(time.time() - t0, 1)}
    horizon = [{"variant": variant, "hour": h, "error_km": hour_km[h] / n,
                "frechet_deg": hour_fre[h] / n} for h in HOURS]
    del model
    torch.cuda.empty_cache()
    return summary, horizon, rows


def plot(horizon_df, path):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    styles = {"sketch": "-o", "random_nkp": "--s", "wrong_nkp": "--^", "oracle_endpoint": ":d"}
    for v, g in horizon_df.groupby("variant", sort=False):
        ax.plot(g["hour"], g["error_km"], styles.get(v, "-"), label=C.LABELS[v], ms=4)
    ax.set_xlabel("Prediction horizon (hours)")
    ax.set_ylabel("Mean position error (km)")
    ax.set_title("SKETCH on public NOAA AIS: error vs. horizon")
    ax.set_xticks(HOURS)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=200)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=list(C.VARIANTS), choices=C.VARIANTS)
    ap.add_argument("--batch-size", type=int, default=64)
    args = ap.parse_args()

    print(f"device: {C.DEVICE} ({torch.cuda.get_device_name(0) if C.DEVICE.type == 'cuda' else 'cpu'})")
    test_dl, train_dl = C.public_windows(args.batch_size)
    loaders = [("test", test_dl), ("train", train_dl)]

    summaries, horizons, rows = [], [], []
    for v in args.variants:
        s, h, r = evaluate(v, loaders)
        print(s)
        summaries.append(s)
        horizons += h
        rows += r

    out = C.results_dir()
    pd.DataFrame(summaries).to_csv(out / "summary.csv", index=False)
    hdf = pd.DataFrame(horizons)
    hdf.to_csv(out / "horizon_errors.csv", index=False)
    pd.DataFrame(rows).to_csv(out / "per_window_fde.csv", index=False)
    plot(hdf, out / "horizon_error.png")
    print(pd.DataFrame(summaries).to_string(index=False))
    print(hdf.pivot(index="hour", columns="variant", values="error_km").round(2).to_string())


if __name__ == "__main__":
    main()
