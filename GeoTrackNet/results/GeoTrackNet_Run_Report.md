# GeoTrackNet - Implementation Run Report (Recent Method)

**Module:** CM4604 Research Trends, Task 5  
**Paper:** Nguyen, Vadaine, Hajduch, Garello & Fablet (2021), "GeoTrackNet - A Maritime Anomaly Detector using Probabilistic Neural Network Representation of AIS Tracks and A Contrario Detection", IEEE Transactions on Intelligent Transportation Systems (arXiv 1912.00682).  
**Code:** GeoTrackNet repository, downloaded as a ZIP; Python and TensorFlow implementation.  
**Run date:** 12 December 2026 (local machine timestamps).

## 1. Summary

The repository's 15 Python files are unchanged: the before/after SHA-256 comparison is empty. The run used the authors' pretrained checkpoint at step 80002 and did not retrain the model. On the 1,271-track test set, the detector flagged 25 tracks, matching the paper's Fig. 6f count; the mean test log-likelihood was -5.886517 versus -5.83 in Table I. The detection log reports zero per-track processing errors.

## 2. Environment

| Item | Verified value |
|---|---|
| Computer | HP 250 G8 Notebook PC |
| OS | Windows 11 Home Single Language, 64-bit |
| CPU | 11th Gen Intel Core i3-1115G4 at 3.00 GHz; 2 cores, 4 logical processors |
| RAM | 16,907,886,592 bytes (about 15.75 GiB / 16 GB) |
| Graphics | Intel UHD Graphics integrated adapter enumerated by Windows. No CUDA/discrete GPU was used; the pipeline ran on CPU. |
| Micromamba | 2.10.0; root `C:\Users\HP ProBook\AppData\Local\micromamba\root` |
| Environment | `geotracknet`; Python 3.6.15 from conda-forge |
| tensorflow | 1.12.0 |
| tensorflow-probability | 0.5.0 |
| dm-sonnet | 1.27 |
| numpy | 1.15.4 |
| scipy | 1.4.1 |
| matplotlib | 3.1.3 |
| pyproj | 2.4.1 |
| protobuf | 3.11.3 |

The import check succeeded and printed `1.12.0`. Versions are recorded in `my_review/environment.txt`; pip freeze identifies TensorFlow as installed from the local wheel. TF 1.15 and TF 2.x were not tested. The `DuplicateFlagError: log_dir` warning for TF 1.15 is a constraint supplied for this reproduction, not an error observed here.

## 3. What Is in the Repository

| File | Purpose |
|---|---|
| `geotracknet.py` | Main entry point for log-probability saving, local maps, and a-contrario detection. |
| `flags_config.py` | CLI flags, four-hot dimensions, data paths, and checkpoint directory naming. |
| `runners.py` | Builds TensorFlow input/model graphs, evaluates tracks, and restores checkpoints. |
| `contrario_utils.py` | False-alarm counting, a-contrario segment selection, and contiguous-segment helpers. |
| `nested_utils.py` | Nested tensor-structure utilities for the recurrent model. |
| `utils.py` | Geographic plots, local log-probability maps, and supporting utilities. |
| `models/vrnn.py` | Variational recurrent neural network cell and latent/generative distributions. |
| `data/datasets.py` | Loads AIS pickles, selects LAT/LON/SOG/COG, downsamples messages, and builds model inputs. |
| `requirements.yml` | Authors' Conda environment specification. |
| `data/ct_2017010203_10_20.zip` | Shipped processed AIS dataset archive. |
| `chkpt/elbo-ct_2017010203_10_20_train.pkl-data_dim-602-latent_size-100-batch_size-50.zip` | Shipped pretrained model archive. |
| `chkpt/elbo-ct_2017010203_10_20_train.pkl-data_dim-602-latent_size-100-batch_size-50/elbo-ct_2017010203_10_20_train.pkl-data_dim-602-latent_size-100-batch_size-50.log` | Authors' 2019 training log, ending at step 80002. |

### How the Method Works

1. AIS messages are downsampled to 10-minute intervals and represented by concatenated one-hot bins for latitude, longitude, speed over ground (SOG), and course over ground (COG), which the code calls a four-hot vector.
2. The VRNN processes the previous input and recurrent state, samples latent states, and evaluates the generative probability of the current AIS point. The supplied model is already trained.
3. The run averages stored point log-weights per track. For local detection, validation-set values populate 0.1-degree latitude/longitude cells; a Gaussian KDE estimates each cell's distribution.
4. At test time, a point is marked unlikely when its cell's estimated CDF is below 0.1. The detector applies its a-contrario false-alarm test to sliding 24-point (four-hour) windows and marks a track abnormal when at least one selected nonzero anomaly segment remains. It is not simply a count of consecutive unlikely points.

`data/datasets.py` selects every second input row (`[::2]`), consistent with the supplied dataset's 5-minute source spacing and 10-minute run resolution. At this resolution, 24 points represent four hours.

The paper comparison settings supplied for this coursework are: cargo/tanker tracks; training 1 January-10 March 2017; validation 11-20 March; test 21-31 March; 10-minute resolution; and tracks of 4-24 hours. These reference dates are not encoded in the output filenames, so they are reported as paper settings rather than independently inferred from this run's files.

## 4. Steps Taken and Commands Run

PowerShell pipeline commands ran from `GeoTrackNet-master\GeoTrackNet-master`.

### Inventory and Hash Baseline

The initial `requirements.yml` read was attempted from the parent directory and failed because the file was one level deeper. A first hash attempt also failed because Windows PowerShell 5.1 lacks `[System.IO.Path]::GetRelativePath`; it wrote no valid baseline. The corrected command recorded 15 `.py` files in `my_review/hashes_before.txt`:

```powershell
$repo = Join-Path (Get-Location) 'GeoTrackNet-master'
$review = Join-Path $repo 'my_review'
New-Item -ItemType Directory -Force -Path $review | Out-Null
Get-ChildItem -Path $repo -Recurse -File -Filter '*.py' | ForEach-Object {
    $hash = Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName
    '{0}  {1}' -f $hash.Hash, $_.FullName.Substring($repo.Length + 1)
} | Sort-Object | Set-Content -Encoding ascii (Join-Path $review 'hashes_before.txt')
```

The baseline timestamp is 11 December 2026, 19:36:28; it has 15 entries.

### Micromamba and Environment

No Conda executable was present. Micromamba was downloaded into the user-local tools directory and extracted with:

```powershell
$install = Join-Path $env:LOCALAPPDATA 'micromamba'
New-Item -ItemType Directory -Force -Path $install | Out-Null
$archive = Join-Path $env:TEMP 'micromamba-win-64.tar.bz2'
Invoke-WebRequest -Uri 'https://micro.mamba.pm/api/micromamba/win-64/latest' -OutFile $archive
tar -xjf $archive -C $install
& (Join-Path $install 'Library\bin\micromamba.exe') --version
```

Micromamba reported 2.10.0. The command set `MAMBA_ROOT_PREFIX` to `%LOCALAPPDATA%\micromamba\root` and invoked the executable by path:

```powershell
$env:MAMBA_ROOT_PREFIX = Join-Path $env:LOCALAPPDATA 'micromamba\root'
$mamba = Join-Path $env:LOCALAPPDATA 'micromamba\Library\bin\micromamba.exe'
& $mamba create -y -n geotracknet -c conda-forge python=3.6 pip
```

The solver installed Python 3.6.15. The first exact-pins install attempt was:

```powershell
& $mamba run -n geotracknet python -m pip install tensorflow==1.12.0 tensorflow-probability==0.5.0 dm-sonnet==1.27 numpy==1.15.4 scipy==1.4.1 matplotlib==3.1.3 tqdm==4.43.0 pyproj==2.4.1 protobuf==3.11.3 h5py==2.10.0 absl-py==0.9.0 wrapt==1.12.1 contextlib2==0.6.0.post1
```

It timed out while downloading the 45,910,780-byte Windows TensorFlow wheel: pip had received about 4.7 MB and reported approximately 4 KB/s. A direct download attempt used:

```powershell
curl.exe -L --retry 3 --connect-timeout 30 --max-time 600 $wheel.url -o .\my_review\wheels\tensorflow-1.12.0-cp36-cp36m-win_amd64.whl
```

That also timed out on repeated 600-second attempts. The wheel was then fetched in parallel HTTP byte ranges of 4,000,000 bytes and assembled in `my_review/wheels/`. Each range request was:

```powershell
curl.exe -L --fail --retry 3 --connect-timeout 30 --max-time 1800 -H "Range: bytes=$first-$last" $downloadUrl -o $destination
```

A local-wheel pip install command with the remaining pins was submitted, but that tool call was cancelled. Its completion is **not recorded**. The submitted command was:

```powershell
$env:MAMBA_ROOT_PREFIX = Join-Path $env:LOCALAPPDATA 'micromamba\root'
$mamba = Join-Path $env:LOCALAPPDATA 'micromamba\Library\bin\micromamba.exe'
$repo = Join-Path (Get-Location) 'GeoTrackNet-master'
$wheel = Join-Path $repo 'my_review\wheels\tensorflow-1.12.0-cp36-cp36m-win_amd64.whl'
& $mamba run -n geotracknet python -m pip install --timeout 300 --retries 5 $wheel tensorflow-probability==0.5.0 dm-sonnet==1.27 numpy==1.15.4 scipy==1.4.1 matplotlib==3.1.3 tqdm==4.43.0 pyproj==2.4.1 protobuf==3.11.3 h5py==2.10.0 absl-py==0.9.0 wrapt==1.12.1 contextlib2==0.6.0.post1
```

Later environment inspection and the saved `pip freeze` verify that the requested versions, including TensorFlow 1.12.0, are installed; the import check succeeded.

### Data and Checkpoint Extraction

The archives were extracted with:

```powershell
$repo = Join-Path (Get-Location) 'GeoTrackNet-master'
Expand-Archive -LiteralPath (Join-Path $repo 'data\ct_2017010203_10_20.zip') -DestinationPath (Join-Path $repo 'data') -Force
Expand-Archive -LiteralPath (Join-Path $repo 'chkpt\elbo-ct_2017010203_10_20_train.pkl-data_dim-602-latent_size-100-batch_size-50.zip') -DestinationPath (Join-Path $repo 'chkpt') -Force
```

The data archive produced `ct_2017010203_10_20_simulated.pkl`, `ct_2017010203_10_20_test.pkl`, `ct_2017010203_10_20_train.pkl`, `ct_2017010203_10_20_valid.pkl`, and `mean.pkl`. The checkpoint archive produced `checkpoint`, `graph.pbtxt`, three `events.out.tfevents.*` files, the author's `.log`, and `.data-00000-of-00001`, `.index`, and `.meta` files for each of steps 79056, 79325, 79591, 79859, and 80002. The `checkpoint` file says `model_checkpoint_path: "model.ckpt-80002"` and lists all five steps.

### Pipeline

Common flags:

```powershell
$common = @('--dataset_dir=./data', '--trainingset_name=ct_2017010203_10_20/ct_2017010203_10_20_train.pkl', '--lat_min=47.5', '--lat_max=49.5', '--lon_min=-7.0', '--lon_max=-4.0', '--latent_size=100', '--batch_size=50', '--num_samples=16', '--learning_rate=0.0003')
```

The commands used `$mamba` defined above, with output captured by `2>&1 | Tee-Object -FilePath ...`:

1. Valid log probabilities:

```powershell
& $mamba run -n geotracknet python .\geotracknet.py --mode=save_logprob @common --testset_name=ct_2017010203_10_20/ct_2017010203_10_20_valid.pkl 2>&1 | Tee-Object -FilePath .\my_review\logs\step1_valid.log
```

The inference progress bar took 2:06. TensorFlow initialization at 01:11:07 and output timestamps through 01:13:15 indicate about 2:08 elapsed.

2. Test log probabilities:

```powershell
& $mamba run -n geotracknet python .\geotracknet.py --mode=save_logprob @common --testset_name=ct_2017010203_10_20/ct_2017010203_10_20_test.pkl 2>&1 | Tee-Object -FilePath .\my_review\logs\step2_test.log
```

The progress bar took 2:11. TensorFlow initialization at 01:13:45 and output timestamps through 01:15:57 indicate about 2:12 elapsed.

3. Validation local map:

```powershell
& $mamba run -n geotracknet python .\geotracknet.py --mode=local_logprob @common --testset_name=ct_2017010203_10_20/ct_2017010203_10_20_valid.pkl 2>&1 | Tee-Object -FilePath .\my_review\logs\step3_local_valid.log
```

The exact command start time is not recorded. Map artifacts were written between 01:16:44 and 01:16:49, shortly after step 2 completed at 01:15:57; this stage completed in under about one minute.

4. Test a-contrario detection:

```powershell
& $mamba run -n geotracknet python .\geotracknet.py --mode=contrario_detection @common --testset_name=ct_2017010203_10_20/ct_2017010203_10_20_test.pkl --contrario_eps=1e-10 2>&1 | Tee-Object -FilePath .\my_review\logs\step4_detection.log
```

The test-track progress took 3:04. Exact process start/end duration is not recorded; the abnormal-track pickle was written at 01:20:16 and the last plot/CSV by 01:21:10. All four stages completed below the 10-minute limit.

After the run, the environment freeze was saved with:

```powershell
& $mamba run -n geotracknet python -m pip freeze | Set-Content -Encoding ascii (Join-Path $repo 'my_review\environment.txt')
```

The first stage wrapper attempted `Set-Location .\GeoTrackNet-master` while its persistent PowerShell terminal was already at the nested repository root. The directory change reported a path-not-found error, but PowerShell remained at the correct current directory and Python ran successfully, as confirmed by its pickle and plot. Later stages used the current directory or an explicit absolute repository path.

Batch size was 50 instead of the README's 32 because the pretrained folder is named `...latent_size-100-batch_size-50`, and `flags_config.py` builds the checkpoint path from the flag. `--contrario_eps=1e-10` matches the README; the paper's epsilon is not stated in the supplied reference.

### Earlier Long Wait and Integrity Check

The exact command from the earlier Copilot terminal around 20:36 on 11 December is **not recorded**. Evidence consistent with a slow TensorFlow download is `my_review/wheels/part-000.bin`, 17,985,647 bytes and timestamped 11 December 2026 at 20:35:55; the completed wheel is 45,910,780 bytes. At 01:07 on 12 December, process snapshots about 30 seconds apart found no GeoTrackNet, pip, Conda/micromamba, Java, or curl process. The only matching Python processes were unrelated Jupyter processes (PIDs 20412, 15500, and 14232); their CPU times did not change. At that time the data, checkpoint, and environment existed, but `results/` did not. This supports a stalled or completed setup/download rather than a pipeline actively processing for hours; it does not identify the exact earlier command.

The post-run hash command wrote `my_review/hashes_after.txt` and compared it with the baseline:

```powershell
$current = Get-ChildItem -Path $repo -Recurse -File -Filter '*.py' | ForEach-Object {
    $hash = Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName
    '{0}  {1}' -f $hash.Hash, $_.FullName.Substring($repo.Length + 1)
} | Sort-Object
$current | Set-Content -Encoding ascii (Join-Path $repo 'my_review\hashes_after.txt')
Compare-Object (Get-Content (Join-Path $repo 'my_review\hashes_before.txt')) (Get-Content (Join-Path $repo 'my_review\hashes_after.txt'))
```

The check reported 15 baseline entries, 15 current Python files, and no differences.

One temporary review-only helper, `my_review/analyze_runs.py`, was created to summarize pickle/CSV outputs and syntax-checked, then removed before pipeline execution. Its exact removal time is not recorded; it was removed after the 01:07 process inspection and before the first pipeline run. Its compiled cache remains as `my_review/__pycache__/analyze_runs.cpython-311.pyc` (4,829 bytes). The 15-file hash comparison still matches.

## 5. Results

| Measure | Paper/reference | This run |
|---|---:|---:|
| Test tracks processed | Not stated in cited result | 1,271 |
| Abnormal test tracks | 25 in Fig. 6f (cargo/tanker, 21-31 March 2017) | 25 |
| Test mean log-likelihood | -5.83 in Table I | -5.886517 |
| Test standard deviation | Not reported in supplied values | 1.800885 |
| Validation tracks | Not reported in supplied values | 1,193 |
| Validation mean log-likelihood | Not reported in supplied values | -5.942630 |
| Validation standard deviation | Not reported in supplied values | 1.705832 |
| Global threshold (mean - 3*std) | Not reported as a global value | -11.289171; filename rounds to `ll_thresh-11.29` |
| Detection errors | Not reported in supplied values | 0 |

The generated `Abnormal_tracks-...png` plots 25 red/orange selected trajectories over dense blue training traffic. Some highlighted paths follow or diverge from the main traffic corridors, with a visible group near the southern edge. This resembles the paper's map-style Fig. 6f and has the same reported count; it is not a vessel-by-vessel match. `Abnormal_tracks2-...png` uses test traffic as the green background. The CSV columns are `MMSI`, `Time_start`, `Time_end`, `Timestamp_start`, and `Timestamp_end`.

Step 3 emitted NumPy warnings such as "Mean of empty slice", "Degrees of freedom <= 0", and invalid division. These arose where validation data left cells empty, so cell mean/std is undefined (NaN). The map files were still written and step 4 completed with zero errors; empty cells remain unsupported rather than valid measurements.

## 6. Changes from the Original Repository

| Area | Change |
|---|---|
| Repository `.py` files | None. All 15 before/after SHA-256 entries match. |
| Data ZIP | Unzipped into `data/ct_2017010203_10_20/`; original ZIP retained. |
| Checkpoint ZIP | Unzipped into `chkpt/elbo-ct_2017010203_10_20_train.pkl-data_dim-602-latent_size-100-batch_size-50/`; original ZIP retained. No retraining. |
| Run flags | Used `--batch_size=50` (checkpoint folder requires 50; README example says 32) and `--contrario_eps=1e-10` (README value). |
| New outputs | Added `results/` and `my_review/`, including logs, environment/hash records, and wheel-download files listed below. |
| Temporary helper | `my_review/analyze_runs.py` was created and removed; its `.pyc` remains. It was outside the owner's source files, and the hashes match. |

## 7. Observations for the Review

- The run restored the authors' checkpoint at step 80002. No training command was run. The authors' 2019 log contains 800 `global_step/sec` samples: arithmetic mean 1.7914 steps/s, range 1.4249-2.3828. At that mean, 80,000 steps correspond to about 12.4 hours of step time on the authors' logged hardware. The laptop's training time was not measured, so a claim that it would take days cannot be verified from this run.
- Inference/detection ran on CPU in minutes: progress bars show about 2:06 for valid log-probability, 2:11 for test log-probability, and 3:04 for the test detection scan. Local-map wall time is not exactly recorded, but its artifacts appeared within about a minute. No DBSCANSD implementation or benchmark was found in this repository, so a direct runtime comparison is unavailable here. This reproduction avoided training cost by using the pretrained checkpoint.
- The commands supplied 16 samples and did not set `--random_seed`; the repository default is `None`. Results can vary between runs. The separate result of 26 detections, including all 25 from this run, is an external check supplied in the coursework instructions; it was not run or verified on this machine.
- The coursework reference states that AIS experts judged 1 of the paper's 25 detections to be a false alarm. No expert labels were available here, so precision or false-alarm rate cannot be measured.
- Reproducing this checkpoint required Python 3.6, TensorFlow 1.12.0, and batch size 50. TensorFlow 1.15/2.x were not tried; the stated TF 1.15 `DuplicateFlagError: log_dir` issue is not a locally reproduced result.

## 8. Files Produced

Sizes are the observed on-disk sizes at report time. Paths are relative to the repository root.

### `results/`

| File | Size (bytes) | Description |
|---|---:|---|
| `results/data/ct_2017010203_10_20/logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_test.pkl-100-missing_data-False-step-80002.pkl` | 6,865,232 | Per-track test sequences, identifiers/times, and log weights. |
| `results/data/ct_2017010203_10_20/logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002.pkl` | 6,964,658 | Per-track validation sequences, identifiers/times, and log weights. |
| `results/data/ct_2017010203_10_20/logprob-elbo-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_test.pkl-latent_size-100-ll_thresh-11.29-missing_data-False-step-80002.png` | 101,339 | Test per-track log-likelihood plot and threshold. |
| `results/data/ct_2017010203_10_20/logprob-elbo-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-latent_size-100-ll_thresh-11.06-missing_data-False-step-80002.png` | 105,975 | Validation per-track log-likelihood plot and threshold. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/Map_logprob-0.1-0.1.pkl` | 248,057 | Validation local log-probability distributions by cell. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/map_density-0.1-0.1.npy` | 4,928 | Per-cell validation sample counts. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/logprob_mean_map.png` | 213,306 | Spatial map of validation log-probability means. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/logprob_std_map.png` | 256,938 | Spatial map of validation log-probability standard deviations. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/List_abnormal_tracks-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_train.pkl-100-missing_data-False-step-80002.pkl` | 237,286 | Serialized list of the 25 detected tracks and anomaly indices. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/Abnormal_tracks-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_test.pkl-latent_size-100-step-80002-eps-1e-10-25.png` | 810,295 | Selected test tracks over the training-set background. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/Abnormal_tracks2-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_test.pkl-latent_size-100-step-80002-eps-1e-10-25.png` | 657,529 | Selected test tracks over the test-set background. |
| `results/data/ct_2017010203_10_20/local_logprob-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_valid.pkl-100-missing_data-False-step-80002/Abnormal_tracks-ct_2017010203_10_20_train.pkl-ct_2017010203_10_20_test.pkl-latent_size-100-step-80002-eps-1e-10-25.csv` | 2,057 | MMSI, UTC start/end strings, and Unix start/end timestamps. |

### `my_review/` (excluding `logs/`)

| File | Size (bytes) | Description |
|---|---:|---|
| `my_review/environment.txt` | 796 | `pip freeze` output for the run environment. |
| `my_review/GeoTrackNet_Run_Report.md` | 24,651 | This reproduction report. |
| `my_review/hashes_before.txt` | 1,264 | Baseline SHA-256 entries for 15 repository Python files. |
| `my_review/hashes_after.txt` | 1,264 | Post-run SHA-256 entries; identical to baseline. |
| `my_review/__pycache__/analyze_runs.cpython-311.pyc` | 4,829 | Bytecode left after the temporary review helper was removed. |
| `my_review/wheels/part-000.bin` | 17,985,647 | Partial TensorFlow wheel download; timestamped 11 Dec 2026, 20:35:55. |
| `my_review/wheels/part-17985647.bin` | 4,000,000 | HTTP range chunk. |
| `my_review/wheels/part-21985647.bin` | 4,000,000 | HTTP range chunk. |
| `my_review/wheels/part-25985647.bin` | 4,000,000 | HTTP range chunk. |
| `my_review/wheels/part-29985647.bin` | 4,000,000 | HTTP range chunk. |
| `my_review/wheels/part-33985647.bin` | 4,000,000 | HTTP range chunk. |
| `my_review/wheels/part-37985647.bin` | 4,000,000 | HTTP range chunk. |
| `my_review/wheels/part-41985647.bin` | 3,925,133 | Final HTTP range chunk. |
| `my_review/wheels/tensorflow-1.12.0-cp36-cp36m-win_amd64.whl` | 45,910,780 | Assembled official TensorFlow 1.12 Windows/Python 3.6 wheel used for the pinned environment. |

### `my_review/logs/`

| File | Size (bytes) | Description |
|---|---:|---|
| `my_review/logs/step1_valid.log` | 12,054 | Console output for valid `save_logprob`. |
| `my_review/logs/step2_test.log` | 10,974 | Console output for test `save_logprob`. |
| `my_review/logs/step3_local_valid.log` | 459,410 | Console output for validation local map; includes NumPy warnings. |
| `my_review/logs/step4_detection.log` | 96,332 | Console output for test a-contrario detection and final track counts. |

The second stochastic run was not performed on this machine in this four-step execution. The user-provided external count of 26 is recorded above as an external check, not as a local result.
