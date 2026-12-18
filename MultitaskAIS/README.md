# MultitaskAIS – Reproduction

**Paper:** Nguyen, Vadaine, Hajduch, Garello & Fablet (2018), *IEEE DSAA 2018*, pp. 331–340, [doi:10.1109/DSAA.2018.00044](https://doi.org/10.1109/DSAA.2018.00044).

**Original code:** <https://github.com/duonginspace/MultitaskAIS> (commit `b2862f2`, 26 March 2020), used unchanged in [original_code/](original_code/). The 20 `.py` files are hash-matched: [results/hashes_before.txt](results/hashes_before.txt) and [results/hashes_after.txt](results/hashes_after.txt).

## What is reproduced

| Task | Original code | Status |
|---|---|---|
| Shared embedding (VRNN, four-hot input of 602 values) | `--mode=save_logprob` | Run |
| Anomaly detection, one log-likelihood threshold for the whole region | output of `save_logprob` | Run |
| Trajectory reconstruction (2-hour gap) | `--mode=traj_reconstruction` | Run on 20 validation tracks |
| Vessel-type identification | `vessel_type_classification.py` | Not runnable: reads data from the authors' own computer |

The repository's later modes `local_logprob` and `contrario_detection` are GeoTrackNet's detector, reproduced in [GeoTrackNet/](../GeoTrackNet/).

## Run

- Python 3.6, TensorFlow 1.12, dm-sonnet 1.27, laptop CPU. Full list: [results/environment.txt](results/environment.txt).
- The authors' trained model (step 80,002, latent size 100, batch size 50), not retrained.
- Only command-line flags are used: Brittany bounds, `--batch_size=50`, `--dataset_dir=./data/` (trailing `/` for Windows).
- Trajectory reconstruction needs `--batch_size=1`, so the model folder is copied under a name ending in `batch_size-1`. The weights are the same.
- About 10 minutes in total.
- Full run: [notebook/](notebook/). To re-run, clone the original repository next to the notebook folder as `MultitaskAIS`, or set `ORIG` in the first cell.

## Data

Brittany AIS data, cargo and tanker vessels, January–March 2017, shipped with the authors' repository. It is not included here because of its size.

| Split | Tracks |
|---|---|
| Validation | 1,193 |
| Test | 1,271 |

## Results

| Measure | Value |
|---|---|
| Mean log-likelihood, validation | −5.94 (std 1.71) |
| Mean log-likelihood, test | −5.89 (std 1.80) |
| Threshold (validation mean − 3 std) | −11.06 |
| Test tracks below the threshold | **24 of 1,271, from 16 vessels** |
| Test tracks below the test set's own threshold (−11.29) | 21 |

Flagged tracks: [results/global_threshold_flagged_tracks.csv](results/global_threshold_flagged_tracks.csv), map: [results/global_threshold_flagged_map.png](results/global_threshold_flagged_map.png). Reconstruction examples: [results/traj_reconstruction/](results/traj_reconstruction/).