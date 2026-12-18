"""Shared helpers for the SKETCH reproduction.

Everything here wraps the authors' code in ../original_code without editing it.
"""
import functools
import math
import random
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "original_code"
RESULTS = ROOT / "results"
sys.path.insert(0, str(ORIG))

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# The authors call torch.load without map_location, so their checkpoints only
# load on a GPU machine. Add it at call time instead of editing their files.
# (Not needed on a CUDA machine; it lets these scripts also run on CPU.)
_torch_load = torch.load
torch.load = functools.partial(_torch_load, map_location=DEVICE)

from models.model_minimind import MiniMindConfig  # noqa: E402
from models.model_minimind_final import MiniMindFinal  # noqa: E402
from utils.dataloader_public import create_public_dataloader  # noqa: E402

PRETRAIN_W = ORIG / "weights_pretrain" / "830_statedict_0.16575811230219328.pth"
SFT_W = ORIG / "weights_sft_new" / "476_statedict_0.004620137336290959.pth"
ENROLLED = ORIG / "enrolled_trajectory.npy"

# Same file list, window sizes and split as evaluate_final_dataloader_public.py
PUBLIC_FILES = [str(ORIG / "data_1_13" / f) for f in (
    "210238000.csv", "210279000.csv", "356285000.csv",
    "414062000.csv", "414066000.csv", "636015239.csv")]
SEQ_LEN, PRED_LEN = 288, 144   # 24 h in, 12 h out, 5-min steps
STEPS_PER_HOUR = 12
SEED = 42

VARIANTS = ("sketch", "random_nkp", "wrong_nkp", "oracle_endpoint")
LABELS = {
    "sketch": "SKETCH (retrieved NKP)",
    "random_nkp": "Random NKP",
    "wrong_nkp": "Wrong NKP (least similar)",
    "oracle_endpoint": "True 12 h endpoint as NKP",
}


def seed_everything(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def rad_to_std(latlon_rad):
    """(lat, lon) in rad -> the model's standardised key-point units."""
    out = latlon_rad.clone()
    out[..., 0] /= math.pi / 3
    out[..., 1] /= math.pi
    return out


class AblationSKETCH(MiniMindFinal):
    """MiniMindFinal with a switch for how the Next Key Point (NKP) is chosen.

    sketch          : authors' method, nearest enrolled trajectory (cosine similarity)
    random_nkp      : a uniformly random point (lat +-60 deg, lon +-180 deg), fixed per window
                      (the authors' own commented-out line in get_target_ids)
    wrong_nkp       : the LEAST similar enrolled trajectory's key point
    oracle_endpoint : the true position 12 h ahead, fed in as the key point.
                      A nearby-target probe, NOT an upper bound: the enrolled
                      NKPs are 56 distinct ports, median ~1,580 km away, so a
                      ~100-300 km target is outside what the model learned.
    """

    def __init__(self, variant="sketch"):
        assert variant in VARIANTS, variant
        cfg = MiniMindConfig(dropout=0.1)
        # Argument order exactly as in the authors' scripts.
        super().__init__(cfg, str(SFT_W), str(PRETRAIN_W), str(ENROLLED))
        self.variant = variant
        self.fixed_target = None  # [B, 2] std units, set per window batch

    def get_target_ids(self, hidden_states, top_k=5, target_ids=None):
        if self.variant == "sketch":
            return super().get_target_ids(hidden_states, top_k, target_ids)
        if self.variant == "wrong_nkp":
            h = torch.nn.functional.normalize(hidden_states.mean(dim=1), p=2, dim=1)
            sims = h @ self.enrolled_hidden_norm.T
            labels = self.enrolled_labels[sims.argmin(dim=1)].clone()
            labels[:, 0] /= math.pi / 3
            labels[:, 1] /= math.pi
            return {"predicted_labels": labels}
        # random_nkp / oracle_endpoint: fixed per window
        return {"predicted_labels": self.fixed_target}


def build_model(variant="sketch"):
    model = AblationSKETCH(variant).to(DEVICE)
    model.eval()
    return model


@torch.no_grad()
def rollout(model, history, future=None, pred_len=PRED_LEN):
    """Autoregressive 12 h forecast, same update rule as the authors' scripts.

    history: [B, SEQ_LEN, 4] (lat rad, lon rad, sog*cos, sog*sin)
    future : [B, pred_len, 2] true (lat, lon) rad, only used by oracle_endpoint
    returns: [B, pred_len, 2] predicted (lat, lon) rad
    """
    B = history.shape[0]
    if model.variant == "random_nkp":
        model.fixed_target = torch.empty(B, 2, device=DEVICE).uniform_(-1, 1)
    elif model.variant == "oracle_endpoint":
        model.fixed_target = rad_to_std(future[:, -1, :2])

    current = history.clone()
    for _ in range(pred_len):
        new_position, _, displacement, _, _ = model(current)
        last = new_position[:, -1, :].clone()
        last[:, :2] = displacement[:, -1, :] + current[:, -1, :2]
        current = torch.cat((current, last[:, :4].unsqueeze(1)), dim=1)
    return current[:, -pred_len:, :2]


def haversine_km(a, b):
    """a, b: [..., 2] (lat, lon) in rad -> great-circle distance in km."""
    dlat = b[..., 0] - a[..., 0]
    dlon = b[..., 1] - a[..., 1]
    h = torch.sin(dlat / 2) ** 2 + torch.cos(a[..., 0]) * torch.cos(b[..., 0]) * torch.sin(dlon / 2) ** 2
    return 2 * 6371.0 * torch.asin(torch.sqrt(h.clamp(0, 1)))


def public_windows(batch_size=64):
    """Public windows, split exactly as the authors' evaluation splits them.

    The authors' script scores both splits. The released weights were trained
    on their private data, so every public window is unseen by the model.
    """
    train_dl, test_dl = create_public_dataloader(
        data_path=PUBLIC_FILES, seq_len=SEQ_LEN, pred_len=PRED_LEN,
        batch_size=batch_size, test_prop=0.2, random_state=SEED)
    return test_dl, train_dl


def split_batch(batch):
    x = batch["input_ids"].to(DEVICE)
    y = batch["output_ids"].to(DEVICE)
    history = x[:, :SEQ_LEN, :]
    future = y[:, SEQ_LEN - 1:SEQ_LEN - 1 + PRED_LEN, :2]
    return history, future


def results_dir(*parts):
    p = RESULTS.joinpath(*parts)
    p.mkdir(parents=True, exist_ok=True)
    return p
