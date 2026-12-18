# DBSCANSD reproduction: audit summary

Repository: github.com/luborliu/DBSCANSD (Liu et al. 2014), local copy at `DBSCANSD-master/`.
Audit date: 2026-12-11. Everything in this folder was produced outside the repo; no `.java` file was edited, reformatted or recompiled.

## 1. Owner's code is unchanged

The local copy is a ZIP download, not a git clone, so each source file was compared by SHA-256 with the file fetched from `raw.githubusercontent.com/luborliu/DBSCANSD/master/`.

| File | SHA-256 (first 16 hex) | Matches upstream |
|---|---|---|
| Cluster.java | 5ec78511b0013b07 | yes |
| DBScanSD.java | 08819586039ceb4d | yes |
| DBScanUtility.java | d4e149af5c993c16 | yes |
| FileIO.java | d043a204bc7b3115 | yes |
| GravityVector.java | 1d1c6e63fea6d59a | yes |
| GravityVectorExtraction.java | d772e0e23145cb93 | yes |
| Main.java | b24462b0ad288b93 | yes |
| MappingPoint.java | 5210aa16ccc80851 | yes |
| TrajectoryPoint.java | c11daf31f4d16f01 | yes |
| README.md | n/a | yes |
| src/test_out_gv.csv | n/a | yes |

The sources were compiled with `javac *.java` inside `src/boliu/dbscansd/`, as the README instructs, so the `.class` files sit next to the sources (timestamp 2026-11-10 10:08). The `.java` files still carry their original extraction timestamp (2026-11-09 09:37). The `bin/` folder holds the Eclipse-built classes shipped with the repo; it was not used.

## 2. Earlier outputs (moved to `../old_appended_run/`)

The student's original `src/output_movingclusters.csv` and `src/output_gv.csv` each held two runs appended into one file, because `FileIO` opens output files in append mode:

| Part | Rows (moving) | GVs | Clusters | Exact command (reproduced byte-for-byte) |
|---|---|---|---|---|
| First (lines 2–4801 / 2–448) | 4,800 | 447 | 71 (0–70) | `java boliu.dbscansd.Main toy_data.csv output 5000 0.03 5 2 2.5 0` (test run with lineNum=5000, minPts=5) |
| Second | 59,580 | 446 | 22 (0–21) | `java boliu.dbscansd.Main toy_data.csv output 70000 0.03 50 2 2.5 0` (README example) |

The cluster index drops from 70 back to 0 at file line 4802 (moving clusters) and line 449 (gravity vectors). The header appears only once, because it is written only when the file is empty. Each part was reproduced exactly by re-running the command shown. No stopping-points run had been made.

`plot_dbscansd.py` and `dbscansd_visualization.png` (drawn from the appended files) were also moved out of `src/` and kept unchanged as evidence. SHA-256 hashes were identical before and after the move.

## 3. Final runs (this folder)

All runs used the already-compiled classes, each to a fresh output name. Commands were run from `audit/final_outputs/`:

```
java -cp ../../DBSCANSD-master/src boliu.dbscansd.Main ../../DBSCANSD-master/src/toy_data.csv out_120000_moving  120000 0.03 50 2 2.5 0
java -cp ../../DBSCANSD-master/src boliu.dbscansd.Main ../../DBSCANSD-master/src/toy_data.csv out_70000_moving    70000 0.03 50 2 2.5 0
java -cp ../../DBSCANSD-master/src boliu.dbscansd.Main ../../DBSCANSD-master/src/toy_data.csv out_70000_stopping  70000 0.03 50 2 2.5 1
```

Console output is in `log_*.txt`. Besides "read N lines", the program prints its own debug lines (`The cluster's maxCOG is …` and pairs like `3,2`).

| Run | Console | Data rows | Clusters | GVs | Compared with | Result |
|---|---|---|---|---|---|---|
| lineNum=120000, moving | read 71854 lines | 61,316 | 22 | 451 | test_out_moving_clusters.csv | **Byte-identical** |
| | | | | | test_out_gv.csv | Identical in 371 of 451 lines; the other 80 differ only in MedianDistance, max \|diff\| = 2.27e-13 (floating-point rounding). All other columns: diff 0 |
| lineNum=70000, moving (README example) | read 70000 lines | 59,580 | 22 | 446 | test_out_* | Not expected to match (different row counts) |
| lineNum=70000, stopping | read 9315 lines | 9,157 | 1 | — | test_out_stoppingclusters.csv | **Byte-identical** |

Every output has exactly one header row and no cluster-index restarts. The lineNum=70000 moving outputs are byte-identical to the second part of the old appended files.

**Which lineNum reproduces the reference outputs:** the authors' `test_out_moving_clusters.csv` and `test_out_gv.csv` come from lineNum=120000, the value in the commented-out line of `Main.java`. The README example uses 70000. toy_data.csv has only 71,854 moving points, so 120000 means "all moving points". For stopping points, both values read all 9,315 points, so the result is the same either way.

## 4. Data sanity checks (all pass)

| Check | 120000 moving | 70000 moving | 70000 stopping |
|---|---|---|---|
| Longitude within −15.0 … −13.8 | pass | pass | pass |
| Latitude within 8.0 … 9.0 | pass | pass | pass |
| SOG rule | > 0.5 (min 3.0, max 24.5) | > 0.5 (min 3.0, max 24.5) | ≤ 0.5 (min 0.0, max 0.5) |
| COG within 0 … 360 | pass | pass | pass |

toy_data.csv: 81,169 records (71,854 with SOG > 0.5 and 9,315 with SOG ≤ 0.5). Longitude ranges from −15.0 to −13.8 and latitude from 8.00007 to 8.99998.

## 5. Figure

`dbscansd_final_visualization.png` was drawn by `audit/plot_final.py`, an extended copy of the student's plotting script, from the lineNum=120000 moving outputs and the stopping output. Grey points are all of toy_data; the stopping cluster is in red. The left panel shows the moving clusters coloured by cluster. The right panel shows gravity vectors, with arrows for mean COG on 1 in 3 GVs.

## 6. Notes

- In this copy and upstream, the reference `test_out_*.csv` files use LF line endings, not CR-only. Comparisons normalised CR/CRLF to LF anyway.
- Only `test_out_gv.csv` was compared with upstream among the CSVs; the download of the larger CSVs failed on a slow network. The reproduction results above independently confirm the local reference files.
- Audit scripts: `audit/audit_outputs.py`, `audit/segments.py`, `audit/verify_final.py` (full report in `verify_report.txt`), `audit/plot_final.py`.
