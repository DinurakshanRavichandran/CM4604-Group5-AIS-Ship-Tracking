# SKETCH – Reproduction

**Paper:** Gan, Li, Xu, Li, Huang, Tu & Chen (2026), *SKETCH: Semantic Key-Point Conditioning for Long-Horizon Vessel Trajectory Prediction*, ICML 2026, PMLR 306, pp. 32860–32875. [proceedings.mlr.press/v306/gan26b](https://proceedings.mlr.press/v306/gan26b.html), [arXiv:2601.18537](https://arxiv.org/abs/2601.18537).

**Original code:** <https://github.com/LinyongGAN/SKETCH> (commit `915ba6b`), used unchanged in [original_code/](original_code/). SHA-256 hashes of the code, weights and enrolled database before and after all runs are identical: [results/hashes_original.txt](results/hashes_original.txt), [results/hashes_after.txt](results/hashes_after.txt).

## Method in one paragraph

SKETCH predicts the next 12 h of a vessel's track from the last 24 h of AIS data (5-min steps, 288 in → 144 out, autoregressive). It first estimates a **Next Key Point (NKP)**, the vessel's navigational intent, by embedding the input track and retrieving the most similar track (cosine similarity) from an enrolled database ([enrolled_trajectory.npy](original_code/enrolled_trajectory.npy), 2,800 tracks, 56 distinct port key points). A MiniMind transformer then predicts velocity conditioned on that NKP, and position is updated with a rhumb-line displacement. Training is two-stage: Stage I motion pre-training with the true NKP, Stage II contrastive fine-tuning of the embedding used for retrieval.

## Run

- Local Windows laptop, NVIDIA RTX 5060 Laptop GPU (8 GB).
- Python 3.10 with PyTorch 2.11 + CUDA 12.8, because the pinned `torch==2.5.1` does not support RTX 50-series GPUs. Full list: [results/environment.txt](results/environment.txt).
- **No retraining.** The authors' released Stage I and Stage II weights are used, because their training data and NKP labels are private.
- Data: the public NOAA AIS sample shipped with the code ([original_code/data_1_13/](original_code/data_1_13/)), same 6 files and windowing as the authors' script: **560 windows**. The weights were trained on the authors' private data, so every public window is unseen.

```powershell
cd SKETCH
uv venv --python 3.10 .venv
uv pip install --python .venv\Scripts\python.exe torch --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv\Scripts\python.exe folium==0.20.0 geopandas==1.0.1 matplotlib==3.9.4 numpy==2.0.2 pandas==2.3.3 pyproj==3.6.1 scikit-learn==1.6.1 shapely==2.0.7 tqdm==4.67.3 transformers==4.40.0

# Weights (*.pth) are excluded by the group .gitignore. Download the two folders
# weights_pretrain/ and weights_sft_new/ from the authors' repository into original_code/.

# 1. Authors' evaluation, unchanged
cd original_code; ..\.venv\Scripts\python.exe evaluate_final_dataloader_public.py; cd ..
# 2. Horizon-wise error + NKP ablation (~10 min)
.venv\Scripts\python.exe reproduction\horizon_ablation.py --batch-size 128
# 3. Example plots and maps
.venv\Scripts\python.exe reproduction\run_inference.py --n 6
```

Run the scripts one at a time: two at once exceed 8 GB of GPU memory.

## Results

### 1. Reproduction (authors' script, unchanged)

Log: [results/logs/authors_eval.log](results/logs/authors_eval.log).

| Metric | Value |
|---|---|
| Windows | 560 |
| Mean squared position error (rad²) | 0.000281 |
| Mean Fréchet distance (degrees) | 0.967 |
| Mean curvature error | 1.37 × 10⁻⁵ |

The paper reports results on the authors' private dataset, so these public-data numbers are a reproduction of the released pipeline, not of the paper's tables. Our wrapper ([reproduction/](reproduction/)) produces exactly the same MSE and Fréchet values, which validates it for the analysis below.

### 2. Error vs. horizon and NKP ablation (our extension)

[reproduction/horizon_ablation.py](reproduction/horizon_ablation.py) runs four variants on the same 560 windows. Only the NKP changes; weights and everything else are identical.

| Variant | NKP fed to the model |
|---|---|
| **SKETCH** | Retrieved from the enrolled database (authors' method) |
| Random NKP | Uniform random point (lat ±60°, lon ±180°), fixed per window (the authors' commented-out line in `get_target_ids`) |
| Wrong NKP | Key point of the *least* similar enrolled track |
| True 12 h endpoint | Ground-truth position 12 h ahead (nearby-target probe) |

Mean position error (km), from [results/horizon_errors.csv](results/horizon_errors.csv) and [results/summary.csv](results/summary.csv):

| Horizon | SKETCH | Random NKP | Wrong NKP | True 12 h endpoint |
|---|---|---|---|---|
| 1 h | **3.6** | 17.5 | 25.0 | 6.6 |
| 3 h | **10.5** | 74.8 | 114.3 | 34.6 |
| 6 h | **36.2** | 171.3 | 264.0 | 100.0 |
| 12 h | **96.6** | 364.3 | 554.6 | 240.5 |
| Mean over 12 h | **40.4** | 174.4 | 267.0 | 105.9 |

![Error vs horizon](results/horizon_error.png)

Example forecasts with all variants overlaid: [results/examples/](results/examples/) (PNG, plus an interactive HTML map of the SKETCH forecast per example).

### Findings

1. **The NKP drives long-horizon accuracy.** Replacing the retrieved NKP with a random or wrong one makes the 12 h error 3.8× and 5.7× worse, and the gap widens with horizon. This supports the paper's central claim.
2. **The model follows the NKP it is given.** A misleading NKP (wrong) hurts more than a random one, so the prediction is steered by the key point, not just by recent motion.
3. **The NKP behaves like a learned set of ports, not an arbitrary coordinate.** The enrolled key points are 56 real ports (median 1,578 km from the end of the input track). Feeding the true 12 h endpoint, which is only ~100–300 km ahead, made predictions *worse* than SKETCH and sometimes reversed the vessel's direction ([example 1](results/examples/example_1.png)). This suggests that, with the released checkpoint, conditioning depends on the known key-point set, which qualifies the paper's open-set claim.

## Notes and limitations

- **Original code untouched.** Our scripts import it. The only runtime adjustment is in [reproduction/common.py](reproduction/common.py): `torch.load` is given `map_location` so the scripts also run without a GPU. The authors' script ran unchanged on PyTorch 2.11.
- **Curvature metric.** The authors' evaluation adds the batch *mean* for the test split (line 96) but the per-window *sum* for the train split (lines 147–148). Our script uses the per-window sum for both, so our curvature (1.98 × 10⁻⁵) differs from theirs (1.37 × 10⁻⁵). All other metrics match. The private-data script `evaluate_final_dataloader.py` (lines 128–129) aggregates correctly, so the paper's results are unaffected.
- **Train + test windows.** The authors' script scores both splits of the public data. This is acceptable because the weights never saw it.
- **Not directly comparable with TrAISformer.** Different data (NOAA Pacific vs. Danish DMA), sampling (5 min vs. 10 min), horizon (12 h vs. 3 h) and metric (single forecast vs. best of 16 samples).
- The ablation is our own extension, not part of the paper.
- GenAI: Claude (Anthropic) was used to help write the wrapper scripts and this README.
