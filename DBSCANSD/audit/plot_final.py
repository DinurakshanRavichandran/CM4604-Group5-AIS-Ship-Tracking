"""Extended version of the student's plot_dbscansd.py (original kept unchanged in
audit/old_appended_run/). Adds: all toy_data points as light-grey background and the
stopping cluster in red. Reads the CSVs only; never touches the DBSCANSD repo.

Usage:
  python plot_final.py <toy_data.csv> <movingclusters.csv> <gv.csv> <stoppingclusters.csv> <out.png>
"""
import sys
import matplotlib
matplotlib.use("Agg")
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

toy_path, mc_path, gv_path, stop_path, out_path = sys.argv[1:6]

toy = pd.read_csv(toy_path)
clusters = pd.read_csv(mc_path)
gv = pd.read_csv(gv_path)
stop = pd.read_csv(stop_path)

# Same statistics as the original script
print("Toy data points:", len(toy))
print("Clustered observations:", len(clusters))
print("Unique cluster IDs:", clusters["clusterindex"].nunique())
print("Gravity vectors:", len(gv))
print("Stopping-cluster points:", len(stop), "in", stop["clusterindex"].nunique(), "cluster(s)")
print("Points per cluster:")
print(clusters["clusterindex"].value_counts().head(10))

fig, axes = plt.subplots(1, 2, figsize=(16, 7))
mean_lat = toy["Latitude"].mean()

for ax in axes:
    # Background: every toy_data point, light grey
    ax.scatter(toy["Longitude"], toy["Latitude"], color="#d4d4d4", s=1,
               alpha=0.5, linewidths=0, rasterized=True, label="all toy_data points", zorder=1)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(alpha=0.2)
    ax.set_aspect(1 / np.cos(np.radians(mean_lat)))

# Panel 1: moving clusters coloured by cluster (as in the original script)
axes[0].scatter(clusters["Longitude"], clusters["Latitude"], c=clusters["clusterindex"],
                cmap="nipy_spectral", s=2, alpha=0.55, linewidths=0, rasterized=True, zorder=2)
axes[0].set_title(f"DBSCANSD moving clusters ({clusters['clusterindex'].nunique()} clusters, "
                  f"{len(clusters):,} points)")

# Panel 2: gravity vectors with mean-COG arrows (same arrow logic as the original)
step = max(1, len(gv) // 120)
sample = gv.iloc[::step]
angles = np.radians(sample["COG"])           # COG: 0 = north, 90 = east
extent = max(clusters["Longitude"].max() - clusters["Longitude"].min(),
             clusters["Latitude"].max() - clusters["Latitude"].min())
arrow_length = 0.018 * extent
u = arrow_length * np.sin(angles)
v = arrow_length * np.cos(angles)
axes[1].scatter(gv["Longitude"], gv["Latitude"], color="black", s=5, alpha=0.6,
                zorder=2, label=f"gravity vectors ({len(gv)})")
axes[1].quiver(sample["Longitude"], sample["Latitude"], u, v, angles="xy",
               scale_units="xy", scale=1, color="#1f5fbf", width=0.003, zorder=3,
               label=f"mean COG arrows (1 in {step} GVs)")
axes[1].set_title("DBSCANSD gravity vectors and mean COG")

# Stopping cluster in red on both panels, with a dark edge so it reads against any cluster hue
for ax in axes:
    ax.scatter(stop["Longitude"], stop["Latitude"], color="#d62728", s=14,
               edgecolors="black", linewidths=0.3, zorder=4,
               label=f"stopping cluster ({len(stop):,} points)")
    cx, cy = stop["Longitude"].mean(), stop["Latitude"].mean()
    ax.annotate("stopping cluster", (cx, cy), xytext=(cx + 0.08, cy + 0.08),
                fontsize=9, arrowprops=dict(arrowstyle="-", color="#333333", lw=0.8), zorder=5)

leg = axes[0].legend(loc="upper left", fontsize=8, framealpha=0.9)
leg.legend_handles[0].set_sizes([20])
leg = axes[1].legend(loc="upper left", fontsize=8, framealpha=0.9)
leg.legend_handles[0].set_sizes([20])

fig.suptitle("DBSCANSD on toy_data.csv: lineNum=120000 (moving), 70000 (stopping); "
             "eps=0.03, minPts=50, maxSpd=2, maxDir=2.5", fontsize=11)
plt.tight_layout(rect=(0, 0.02, 1, 0.96))
plt.savefig(out_path, dpi=250)
print("saved", out_path)
