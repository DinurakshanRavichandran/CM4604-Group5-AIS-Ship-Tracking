# DBSCANSD - Complete Study and Reproduction Guide

This folder contains the original DBSCANSD implementation, its reference data and outputs, a viva/demo copy, and a reproducible audit of the original Java program. It documents the implementation from the input CSV through clustering, gravity-vector extraction, stopping-point clustering, output files, verification, and plotting.

## Table of Contents

1. [What DBSCANSD Is](#what-dbscansd-is)
2. [Folder Structure](#folder-structure)
3. [Algorithm Overview](#algorithm-overview)
4. [Input Data](#input-data)
5. [Java Source Inventory](#java-source-inventory)
6. [Build and Run](#build-and-run)
7. [Command-Line Parameters](#command-line-parameters)
8. [Moving-Point Workflow](#moving-point-workflow)
9. [Stopping-Point Workflow](#stopping-point-workflow)
10. [Output CSV Formats](#output-csv-formats)
11. [Reproduced Runs](#reproduced-runs)
12. [Viva/Demo Assets](#vivademo-assets)
13. [Audit and Verification](#audit-and-verification)
14. [Visualization](#visualization)
15. [Known Behavior and Limitations](#known-behavior-and-limitations)
16. [Dependencies and Environment](#dependencies-and-environment)
17. [License and References](#license-and-references)

## What DBSCANSD Is

DBSCANSD is an extension of DBSCAN for maritime and other trajectory data. It adds trajectory attributes to density-based spatial clustering:

- **Spatial density:** longitude and latitude distance.
- **Speed similarity:** Speed Over Ground (SOG).
- **Direction similarity:** Course Over Ground (COG).

The implementation separates records into moving and stopping trajectories by SOG:

- Moving point: `SOG > 0.5`
- Stopping point: `SOG <= 0.5`

For moving points, the program can create two kinds of output:

1. the original points grouped by cluster index; and
2. Gravity Vectors (GVs) that summarize each cluster as 0.01-grid-width cells projected along the cluster's average direction.

The original README also mentions Sampled Stopping Points (SSP), but the present implementation does not implement that additional abstraction. It does implement the direct clustering of stopping points.

The method is intended for AIS trajectories and can also be applied to vehicles, pedestrians, hurricanes, animals, or other trajectory datasets.

## Folder Structure

```text
DBSCANSD/
|-- README.md
|-- .gitkeep
|-- Original Code/
|   `-- DBSCANSD-master/
|       |-- README.md                 Original upstream README
|       |-- LICENSE.md               MIT license
|       |-- .classpath               Eclipse Java classpath
|       |-- .project                 Eclipse project metadata
|       |-- .settings/               Eclipse compiler/resource settings
|       |-- src/
|       |   |-- boliu/dbscansd/      Java source and compiled .class files
|       |   |-- toy_data.csv         81,169-row demonstration AIS dataset
|       |   `-- test_out_*.csv       Reference outputs
|       `-- bin/
|           |-- boliu/dbscansd/      Eclipse-built compiled classes
|           `-- toy_data.csv         Copy of demonstration data
|-- audit/
|   |-- audit_outputs.py             Data/output audit helpers
|   |-- verify_final.py              Verifies final CSV runs
|   |-- plot_final.py                Generates the combined visualization
|   |-- segments.py                  Splits appended outputs into segments
|   |-- upstream_raw/                Unmodified upstream source snapshots
|   `-- final_outputs/
|       |-- SUMMARY.md               Concise audit report
|       |-- verify_report.txt        Verification output
|       |-- dbscansd_final_visualization.png
|       |-- cmd_*.txt                Exact commands used
|       |-- log_*.txt                Console output for each run
|       `-- out_*.csv                Reproduced final CSV outputs
`-- viva_demo/
    |-- run_commands.txt              Viva/run commands and console evidence
    |-- toy_data.csv                  Demo input copy
    |-- output_gv.csv                 Demo gravity-vector output
    |-- output_movingclusters.csv     Demo moving-cluster output
    `-- output_stoppingclusters.csv   Demo stopping-cluster output
```

The Eclipse project is configured for Java SE 1.6 and uses `src/` as source and `bin/` as output.

## Algorithm Overview

The end-to-end moving-point pipeline is:

1. Parse the command-line arguments.
2. Open `toy_data.csv` or another compatible AIS CSV.
3. Skip the header.
4. Read records in input order.
5. Reject records outside the selected SOG class.
6. `countt` counts accepted points, not every source row.
7. Convert `SOG` and `COG` values equal to `"None"` to `0.0`.
8. Convert the timestamp `yyyyMMdd_HHmmss` to a relative Unix-style second value.
9. Apply the DBSCANSD density test to every trajectory point.
10. Record core points and their density-reachable neighbors.
11. Merge overlapping temporary clusters periodically and at the end.
12. For moving records, extract gravity vectors from each cluster.
13. Write the cluster points and GVs as separate CSV files.

For stopping points, step 12 is omitted and each stopping-point cluster is written directly.

### Density Reachability

`DBScanUtility.isDensityReachable(...)` declares two points density-reachable when all of the following are true:

- Euclidean spatial distance in longitude-latitude coordinates is at most `eps`.
- For moving points, the absolute COG difference is strictly less than `maxDir`.
- For moving points, the absolute SOG difference is strictly less than `maxSpd`.
- For stopping points, spatial distance alone is considered.

The moving-point formula is:

```text
distance(p1, p2) <= eps
AND |COG(p1) - COG(p2)| < maxDir
AND |SOG(p1) - SOG(p2)| < maxSpd
```

The stopping-point formula is:

```text
distance(p1, p2) <= eps
```

The spatial calculation is not Haversine distance; it calculates:

```text
sqrt((lon1 - lon2)^2 + (lat1 - lat2)^2)
```

Therefore, `eps` operates in longitude/latitude coordinate units rather than metres or kilometres.

### Core-Point and Cluster Merge Rules

`DBScanSD.isCorePoint(...)` scans all loaded points and counts density-reachable points. A point is core if the count is at least `minPoints`.

Core points are marked:

- `isVisited`
- `isCorePoint`

Temporary clusters are merged when a core point from one cluster is present in the other cluster. This merge process is repeated until no cluster pair can be merged. The implementation also triggers merge passes at index 4096, multiples of 4096, and the final input index.

No explicit noise output is generated. The moving/stopping output contains only assigned cluster points.

## Input Data

The demonstration input is `Original Code/DBSCANSD-master/src/toy_data.csv`.

Each record contains six columns:

| Column | Meaning |
|---|---|
| `MMSI` | Maritime Mobile Service Identity or vessel/trip identifier |
| `Time` | AIS timestamp in `yyyyMMdd_HHmmss` format |
| `SOG` | Speed Over Ground |
| `Longitude` | Longitude in decimal degrees |
| `Latitude` | Latitude in decimal degrees |
| `COG` | Course Over Ground in degrees |

The source file has:

- 81,169 total records
- 71,854 moving records with `SOG > 0.5`
- 9,315 stopping records with `SOG <= 0.5`
- Longitude range approximately `-15.0` to `-13.8`
- Latitude range approximately `8.00007` to `8.99998`

`None` values for `SOG` or `COG` are converted to `0.0`. For moving-point runs, a converted `SOG=0.0` is filtered out because it is not moving.

The timestamp is parsed by `SimpleDateFormat("yyyyMMdd_HHmmss")`. It is stored as seconds relative to `1351738800` (`2012-11-01 12:00:00 UTC` in the implementation's epoch calculation). The timestamp is parsed but not used by the clustering density check.

## Java Source Inventory

### `Main.java`

The command-line entry point.

- Requires exactly eight arguments.
- Parses `lineNum`, `eps`, `minPts`, `maxSpd`, and `maxDir`.
- Converts argument 7 into `isStopPoint`: `0` means moving, `1` means stopping.
- Calls `executeAlgorithm(...)`.
- Calls `DBScanSD.applyDBScanSD(...)`.
- For moving clusters, extracts GVs and writes both GV and moving-cluster CSV files.
- For stopping clusters, writes only stopping-cluster CSV files.

The private `executeAlgorithm(...)` method sets the file stem and appends `_gv.csv`, `_movingclusters.csv`, or `_stoppingclusters.csv`.

### `DBScanSD.java`

The density-based clustering implementation.

- Iterates trajectory points.
- Calls `isCorePoint(...)`.
- Creates temporary clusters.
- Calls `mergeClusters(...)`.
- Merges overlapping cluster sets.
- Returns `ArrayList<Cluster>`.

### `DBScanUtility.java`

The direct density-reachability comparison.

- Calculates Euclidean longitude/latitude distance.
- Applies the spatial, COG, and SOG thresholds.
- Ignores COG and SOG in stopping mode.

### `FileIO.java`

Input and output operations.

- Opens input as UTF-8 text.
- Uses a 5 MB buffered reader.
- Skips `MMSI` header rows.
- Filters moving/stopping records.
- Writes output in append mode.
- Writes one header only if the output file is newly created and empty.
- Converts timestamps to seconds.

### `TrajectoryPoint.java`

Core point model.

Stores:

- MMSI
- timestamp
- longitude
- latitude
- SOG
- COG
- visited state
- core-point state

### `Cluster.java`

Stores a set of trajectory points and cluster average properties.

The average COG is calculated as the arithmetic mean of all point COG values. It also prints the cluster minimum and maximum COG to the console.

### `MappingPoint.java`

Extends `TrajectoryPoint` with a one-dimensional `mappingtude`.

The mapping point transforms each cluster point onto the cluster's average-direction axis. The axis projection has separate formulas for COG quadrants:

- 0 to 90 degrees
- 90 to 180 degrees
- 180 to 270 degrees
- 270 to 360 degrees

### `GravityVector.java`

Extends `TrajectoryPoint` and adds `MedianDistance`.

A GV therefore contains:

- longitude
- latitude
- mean COG
- mean SOG
- median distance of points in the grid cell

### `GravityVectorExtraction.java`

Extracts GVs from a cluster.

1. Computes the cluster average COG.
2. Converts every point to a `MappingPoint`.
3. Sorts mapping points along the cluster axis.
4. Groups points within a 0.01 grid width.
5. Computes average longitude and latitude.
6. Computes average SOG and COG.
7. Calculates GPS distance from each point to the GV mean.
8. Uses the median percentile of those distances.

GPS distance is calculated using an Earth radius of 3958.75 miles and converted to metres with a 1609 conversion factor.

The code prints a pair for every GV cell:

```text
<points in cell>,<median percentile index>
```

## Build and Run

From the repository root on Windows, use the project source directory.

### Compile

```powershell
Set-Location "DBSCANSD\Original Code\DBSCANSD-master\src"
javac -d . boliu\dbscansd\*.java
```

The upstream README uses:

```bash
cd src/boliu/dbscansd
javac *.java
cd ../..
java boliu.dbscansd.Main toy_data.csv output 70000 0.03 50 2 2.5 0
```

From `DBSCANSD-master/src`, the compiled command is:

```text
java -cp src boliu.dbscansd.Main src/toy_data.csv output 70000 0.03 50 2 2.5 0
```

On Windows, the audited commands use a classpath relative to `audit/final_outputs`:

```powershell
Set-Location "DBSCANSD\audit\final_outputs"
java -cp ../../DBSCANSD-master/src boliu.dbscansd.Main ../../DBSCANSD-master/src/toy_data.csv out_70000_moving 70000 0.03 50 2 2.5 0
```

Be careful that the audited command paths refer to `DBSCANSD/Original Code/DBSCANSD-master`, but use `..\..` from `audit/final_outputs` to reach the original project. The commands used in this study are recorded literally in `audit/final_outputs/cmd_*.txt`.

### Eclipse

The original project can be imported into Eclipse as `DBSCANSD-master`. `.classpath` targets Java SE 1.6 and uses `src` as source and `bin` as output.

## Command-Line Parameters

```text
java boliu.dbscansd.Main <input> <output-stem> <lineNum> <eps> <minPts> <maxSpd> <maxDir> <isStop>
```

| Position | Parameter | Meaning | Example |
|---|---|---|---|
| 1 | `input` | Input CSV path | `toy_data.csv` |
| 2 | `output-stem` | Base name for generated CSV files | `output` |
| 3 | `lineNum` | Maximum number of selected class points to read | `70000` |
| 4 | `eps` | Spatial radius in longitude/latitude coordinate units | `0.03` |
| 5 | `minPts` | Minimum density-neighbor count for a core point | `50` |
| 6 | `maxSpd` | Maximum allowed absolute SOG difference | `2` |
| 7 | `maxDir` | Maximum allowed absolute COG difference | `2.5` |
| 8 | `isStop` | `0` for moving points; `1` for stopping points | `0` |

Important `lineNum` behavior:

- It is not a hard maximum over all source rows.
- `FileIO.readFile` continues reading source rows while it has found fewer than `lineNum` records in the selected class.
- Moving mode excludes stopping records and increments `countt` only for moving records.
- Stopping mode excludes moving records and increments `countt` only for stopping records.
- If the file has fewer selected records than `lineNum`, the program loads all selected records.

With toy data:

- `lineNum=70000` loads 70,000 of 71,854 moving records.
- `lineNum=120000` loads all 71,854 moving records.
- Any `lineNum >=9315` loads all 9,315 stopping records.

If a wrong number of arguments is supplied, `Main` prints a usage message. Invalid numeric arguments print:

```text
Please check your input parameters are in correct format and order.
```

## Moving-Point Workflow

For moving mode:

```text
java ...Main <input> <stem> <lineNum> <eps> <minPts> <maxSpd> <maxDir> 0
```

The program creates:

- `<stem>_movingclusters.csv`
- `<stem>_gv.csv`

Example:

```text
java ...Main toy_data.csv output 70000 0.03 50 2 2.5 0
```

This creates:

- `output_movingclusters.csv`
- `output_gv.csv`

For every cluster, `GravityVectorExtraction`:

1. calculates mean COG;
2. projects cluster points onto that mean-direction axis;
3. sorts by projected position;
4. partitions points into 0.01-width bins;
5. averages longitude, latitude, SOG, and COG for each bin;
6. calculates the 50th-percentile distance from points in the bin to the bin GV.

The output maintains one cluster index for each discovered cluster.

## Stopping-Point Workflow

Stopping mode:

```text
java ...Main <input> <stem> <lineNum> <eps> <minPts> <maxSpd> <maxDir> 1
```

The program creates only:

```text
<stem>_stoppingclusters.csv
```

Stopping mode does not use `maxSpd` or `maxDir` during density reachability. It is equivalent to spatial DBSCAN for points with `SOG <= 0.5`.

The audit's stopping run used:

```text
out_70000_stopping 70000 0.03 50 2 2.5 1
```

It loaded 9,315 stopping records and produced 9,157 assigned rows in one stopping cluster.

## Output CSV Formats

### Moving-cluster output

```text
clusterindex,Longitude,Latitude,SOG,COG
```

| Column | Meaning |
|---|---|
| `clusterindex` | Integer cluster identifier |
| `Longitude` | Original longitude |
| `Latitude` | Original latitude |
| `SOG` | Original speed |
| `COG` | Original course |

### Gravity-vector output

```text
clusterindex,Longitude,Latitude,SOG,COG,MedianDistance
```

| Column | Meaning |
|---|---|
| `clusterindex` | Cluster identifier |
| `Longitude` | Mean longitude of the grid cell |
| `Latitude` | Mean latitude of the grid cell |
| `SOG` | Mean SOG of the grid cell |
| `COG` | Mean COG of the grid cell |
| `MedianDistance` | 50th-percentile GPS distance within the grid cell |

### Stopping-cluster output

```text
clusterindex,Longitude,Latitude,SOG,COG
```

The stopping output uses the same point columns as moving output but is not accompanied by GV output.

## Reproduced Runs

The audit compiled the Java source with `javac *.java`, used the already-compiled source classes, and ran each command from `audit/final_outputs`.

### 120,000 moving

```text
java -cp ../../DBSCANSD-master/src boliu.dbscansd.Main ../../DBSCANSD-master/src/toy_data.csv out_120000_moving 120000 0.03 50 2 2.5 0
```

Result:

- 71,854 moving points are available.
- `lineNum=120000` therefore loads all moving points.
- 61,316 cluster-point rows.
- 451 gravity vectors.
- 22 clusters.
- Byte-identical moving-cluster output compared with `test_out_moving_clusters.csv`.
- The GV output differs from `test_out_gv.csv` only in `MedianDistance`.
- Maximum `MedianDistance` floating-point difference: `2.274e-13`.

This run reproduces the authors' test moving outputs.

### 70,000 moving

```text
java -cp ../../DBSCANSD-master/src boliu.dbscansd.Main ../../DBSCANSD-master/src/toy_data.csv out_70000_moving 70000 0.03 50 2 2.5 0
```

Result:

- 59,580 cluster-point rows.
- 446 gravity vectors.
- 22 clusters.
- The moving-cluster rows exactly match the second segment of the previously appended student output.
- This is the command used in the upstream README example, not the command that creates the authors' full `test_out_*` moving references.

### 70,000 stopping

```text
java -cp ../../DBSCANSD-master/src boliu.dbscansd.Main ../../DBSCANSD-master/src/toy_data.csv out_70000_stopping 70000 0.03 50 2 2.5 1
```

Result:

- Console reports 9,315 selected lines.
- 9,157 cluster-point rows.
- 1 cluster.
- Byte-identical to `test_out_stoppingclusters.csv`.

### Data Range Sanity

All final output checks pass:

| Check | 120k moving | 70k moving | 70k stopping |
|---|---:|---:|---:|
| Longitude in `[-15, -13.8]` | Pass | Pass | Pass |
| Latitude in `[8, 9]` | Pass | Pass | Pass |
| COG in `[0, 360]` | Pass | Pass | Pass |
| Every moving SOG `> 0.5` | Pass, 3.0 to 24.5 | Pass, 3.0 to 24.5 | N/A |
| Every stopping SOG `<= 0.5` | N/A | N/A | Pass, 0.0 to 0.5 |

## Viva/Demo Assets

The `viva_demo/` directory contains ready-to-use demonstration data and outputs.

`run_commands.txt` lists the exact 120k moving, 70k moving, and 70k stopping commands, plus the relevant console output. It also serves as a concise viva evidence sheet.

The demo includes:

- `toy_data.csv`: input copy
- `output_gv.csv`: gravity vectors
- `output_movingclusters.csv`: moving points
- `output_stoppingclusters.csv`: stopping points
- `run_commands.txt`: commands and console evidence

The demo output is suitable for plots and for explaining:

- multiple moving lanes
- one large stopping location
- cluster indices
- GV mean position
- GV mean direction and speed

## Audit and Verification

### Source Provenance

The local source was compared by SHA-256 against the upstream raw source. The nine upstream Java files and original README match the upstream snapshots; no Java source was edited during the audit.

The `.class` files next to `src/boliu/dbscansd/` were compiled directly with `javac *.java`.

The `bin/` directory contains Eclipse-built classes shipped in the repository and was not used for the audited runs.

### Appended-Output Investigation

The audit found that earlier moving-cluster and GV output files contained two runs appended into one file. This happened because `FileIO` opens files with append mode.

The two moving segments were:

| Segment | Command | Moving rows | GVs | Clusters |
|---|---|---:|---:|---:|
| First | `lineNum=5000, minPts=5` | 4,800 | 447 | 71, indices 0-70 |
| Second | `lineNum=70000, minPts=50` | 59,580 | 446 | 22, indices 0-21 |

The cluster index drops at file boundaries, and the header appears only once. The audit moved or replaced old evidence rather than altering source code.

The second segment is byte-identical to the reproduced 70k moving output.

### Audit Scripts

#### `audit/audit_outputs.py`

Read-only audit script.

Usage:

```text
python -I audit_outputs.py <repo_src_dir>
```

It:

- normalizes CRLF and CR line endings;
- reports headers and data rows;
- counts distinct clusters;
- detects cluster-index restarts;
- calculates column minima and maxima;
- compares output against reference files;
- summarizes toy-data SOG classes and coordinate ranges.

#### `audit/verify_final.py`

Verifies the three final reproduced runs.

Usage:

```text
python -I verify_final.py <repo_src_dir> <final_outputs_dir>
```

It validates:

- data-row counts;
- cluster counts;
- header count;
- cluster-index continuity;
- longitude, latitude, COG, and SOG ranges;
- byte identity after line-ending normalization;
- per-column floating-point differences.

The full report is `audit/final_outputs/verify_report.txt`.

#### `audit/segments.py`

Splits appended output CSV files at cluster-index decreases.

It identifies:

- index restart file lines;
- segment row counts;
- distinct cluster counts;
- cluster index ranges.

The script does not modify source data.

## Visualization

`audit/plot_final.py` creates `audit/final_outputs/dbscansd_final_visualization.png`.

It:

- loads `toy_data.csv`;
- loads 120k moving cluster points;
- loads 120k moving GVs;
- loads 70k stopping-cluster points;
- uses an equal/aspect-corrected coordinate view;
- draws every toy-data point in light grey;
- draws moving clusters in a spectral cluster color map;
- draws GVs as black points;
- draws mean-COG arrows for sampled GVs;
- draws the stopping cluster in red;
- adds legends and a stopping-cluster annotation.

The visualization has two panels:

1. moving clusters plus stopping cluster;
2. gravity vectors, mean-COG arrows, and stopping cluster.

The plot script requires Python packages `pandas`, `numpy`, and `matplotlib`.

A compact plotting command is:

```powershell
python -I .\audit\plot_final.py `
  ".\Original Code\DBSCANSD-master\src\toy_data.csv" `
  ".\audit\final_outputs\out_120000_moving_movingclusters.csv" `
  ".\audit\final_outputs\out_120000_moving_gv.csv" `
  ".\audit\final_outputs\out_70000_stopping_stoppingclusters.csv" `
  ".\audit\final_outputs\dbscansd_final_visualization.png"
```

## Known Behavior and Limitations

### Confined Implementation Scope

The original README states that stopping-point generation as SSP output was not included. This implementation clusters stopping points directly but does not generate the separate abstract SSP stage described in the paper.

### Append Mode

All writers open CSV files with append mode. Reusing an existing output stem appends new runs to existing files. Headers are written only when a file is first created and is empty. Use new or deleted output names for clean, isolated runs.

### Selected-Point `lineNum`

`lineNum` is applied after moving/stopping filtering. It therefore means the number of selected points, not the number of source CSV rows.

### Visited and Merge Logic

The implementation merges clusters in periodic passes. Its visited optimization includes special cases for index 4096 and the final index. It is suitable for this reproduction but is not a textbook, graphically complete implementation of standard DBSCAN.

### Spatial Units

`eps` compares raw longitude-latitude coordinate differences. It is not automatically converted to metres and should be chosen for the coordinate scale of the dataset.

### COG Comparison

COG differences use direct absolute difference:

```text
|COG1 - COG2|
```

It does not treat the 359/1-degree boundary as circularly close. COG filtering is not applied to stopping points.

### Timestamp

The timestamp is stored by `TrajectoryPoint`, but the clustering density method does not use time or MMSI in the density predicate.

### No Noise Column

Noise points are not written as a dedicated category.

### GV Median Distance

The GV median routine is a custom implementation based on a sorted array and the 50th percentile index. It can exhibit tiny floating-point differences under Java/platform numeric behavior.

### Runtime

The implementation is a dense, in-memory implementation. Runtime varies with:

- input size;
- `eps`;
- `minPts`;
- number of core-point scans;
- merge passes.

It may require substantial memory for AIS-scale datasets.

### Input Format

Input parsing expects exactly:

```text
MMSI,Time,SOG,Longitude,Latitude,COG
```

It reads comma-separated values and assumes at least six fields per data row.

## Dependencies and Environment

### Java

- Java source is Eclipse-configured for Java SE 1.6.
- Standard library only: no third-party Java dependencies.
- Main package: `boliu.dbscansd`.

### Python Audit

The verification and plotting scripts use:

- Python 3
- `pandas`
- `numpy`
- `matplotlib`

The audit scripts are read-only and do not modify Java source or upstream files.

### Build Outputs

There are two compiled output locations:

- `src/boliu/dbscansd/*.class`: manually compiled source classes used by the audit.
- `bin/boliu/dbscansd/*.class`: Eclipse output shipped with the original folder.

For predictable audit behavior, compile with `javac` and run from `src` using `-cp`.

## License and References

The original code is licensed under the MIT License:

```text
Copyright 2013-2017 Bo Liu luborliu@gmail.com
```

The license permits use, copying, modification, merging, publishing, distribution, sublicensing, and sale subject to preserving copyright and permission notices.

### Primary DBSCANSD Reference

Liu, Bo, et al. "Knowledge-based clustering of ship trajectories using density-based approach." *2014 IEEE International Conference on Big Data*, 2014.

### DBSCAN Reference

Ester, Martin, Hans-Peter Kriegel, Jörg Sander, and Xiaowei Xu. "A Density-Based Algorithm for Discovering Clusters in Large Spatial Databases with Noise." KDD, 1996.
