"""Draws report Figure 6: TrAISformer mean prediction error at 1, 2 and 3 hours,
our run against the values published by Nguyen and Fablet (2024).

Our values are the errors printed by the authors' evaluation code in our run
(TrAISformer/results), in km: 0.8202, 1.7010, 2.9270. They are divided by 1.852
to give nautical miles, the unit of the paper.

Usage: python plot_traisformer_errors.py [output.png]
"""
import sys

import matplotlib.pyplot as plt

horizon_h = [1, 2, 3]
our_run_km = [0.8202, 1.7010, 2.9270]          # our run, authors' evaluation code
our_run_nmi = [v / 1.852 for v in our_run_km]
trais_paper_nmi = [0.48, 0.94, 1.64]           # Nguyen and Fablet (2024), TrAISformer
geotracknet_paper_nmi = [0.72, 1.59, 2.67]     # Nguyen and Fablet (2024), GeoTrackNet

BLUE, INK, GREY = "#1f6fd1", "#1a1a1a", "#8c8c8c"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

fig, ax = plt.subplots(figsize=(4.3, 2.3))
ax.plot(horizon_h, geotracknet_paper_nmi, color=GREY, lw=1.4, ls=(0, (1, 1.5)),
        marker="^", ms=5, label="GeoTrackNet (paper)")
ax.plot(horizon_h, trais_paper_nmi, color=INK, lw=1.4, ls=(0, (4, 2)),
        marker="s", ms=4.5, mfc="white", label="TrAISformer (paper)")
ax.plot(horizon_h, our_run_nmi, color=BLUE, lw=1.8, marker="o", ms=5,
        label="TrAISformer (our run)")
ax.set_xticks([1, 2, 3])
ax.set_xticklabels(["1 h", "2 h", "3 h"])
ax.set_xlim(0.85, 3.15)
ax.set_ylim(0, 2.9)
ax.set_xlabel("Prediction horizon")
ax.set_ylabel("Mean error (nmi)")
ax.set_title("Our run matched the published TrAISformer errors", loc="left", fontsize=9)
ax.text(3.06, geotracknet_paper_nmi[-1], "GeoTrackNet\n(paper)", va="center", fontsize=8, color="#6b6b6b")
ax.text(3.06, trais_paper_nmi[-1] + 0.13, "TrAISformer (paper)", va="center", fontsize=8, color=INK)
ax.text(3.06, our_run_nmi[-1] - 0.13, "TrAISformer (our run)", va="center", fontsize=8, color=BLUE)

out = sys.argv[1] if len(sys.argv) > 1 else "traisformer_errors.png"
fig.savefig(out, dpi=400, bbox_inches="tight")
print("saved", out, [round(v, 3) for v in our_run_nmi])
