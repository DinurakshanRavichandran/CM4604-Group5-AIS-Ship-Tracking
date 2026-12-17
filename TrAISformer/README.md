# TrAISformer – Reproduction

**Paper:** Nguyen & Fablet (2024), *IEEE Access* 12, [doi:10.1109/ACCESS.2024.3349957](https://doi.org/10.1109/ACCESS.2024.3349957).

**Original code:** <https://github.com/CIA-Oceanix/TrAISformer> (commit `433de39`), used unchanged in [original_code/](original_code/). SHA-256 hashes of the `.py` files are in [results/hashes_original.txt](results/hashes_original.txt).

## Run

- Google Colab, NVIDIA T4 GPU.
- Separate Python 3.8 environment with PyTorch 1.6, because Colab's current libraries break the original code. `MPLBACKEND=Agg`.
- Trained from scratch with the authors' default settings for 50 epochs. The epoch with the best validation loss was kept.
- About 2 h training, 12 min evaluation.
- Full run: [notebook/](notebook/).

## Data

DMA dataset from the authors' repository. It is not included here because of its size.

| Split | Tracks |
|---|---|
| Train | 9,144 |
| Validation | 1,291 |
| Test | 1,453 |

## Results

Mean prediction error, best of 16 sampled futures:

| Horizon | Our run | Paper |
|---|---|---|
| 1 h | 0.820 km = 0.44 nmi | 0.48 nmi |
| 2 h | 1.701 km = 0.92 nmi | 0.94 nmi |
| 3 h | 2.927 km = 1.58 nmi | 1.64 nmi |

Best validation loss 1.40 at epoch 12. The model overfits after that, but the saved model is the epoch-12 one.
