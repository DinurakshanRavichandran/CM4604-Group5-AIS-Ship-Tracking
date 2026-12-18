# GeoTrackNet – Reproduction

**Paper:** Nguyen, Vadaine, Hajduch, Garello & Fablet (2022), *IEEE Transactions on Intelligent Transportation Systems* 23(6), [doi:10.1109/TITS.2021.3055614](https://doi.org/10.1109/TITS.2021.3055614).

**Original code:** <https://github.com/CIA-Oceanix/GeoTrackNet>, used unchanged in [original_code/](original_code/). The 15 `.py` files are hash-matched: [results/hashes_before.txt](results/hashes_before.txt) and [results/hashes_after.txt](results/hashes_after.txt).

## Run

- Python 3.6, TensorFlow 1.12.
- Run with `--batch_size=50`. The README's 32 does not match the checkpoint.
- Full steps: [results/GeoTrackNet_Run_Report.md](results/GeoTrackNet_Run_Report.md).

## Data

The checkpoint and the dataset are not included here because of their size. They come with the authors' repo.

## Results

25 abnormal tracks out of 1,271 test tracks, the same count as the paper. Mean test log-likelihood −5.89 (paper −5.83).
