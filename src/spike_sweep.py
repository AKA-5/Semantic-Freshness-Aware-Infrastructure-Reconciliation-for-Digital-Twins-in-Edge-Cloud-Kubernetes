"""
Spike-amplitude sweep: does the advantage of persistence survive when transient spikes are
SMALLER than the real jumps (+-8)? In the main workloads spikes (+10) are larger than jumps, so
only duration can separate them. Here the spike amplitude goes from 2 to 14 on the default
workload, and every cost-matched baseline is re-matched at each amplitude.
Policies: persistence (theta=4, c=3), event-driven (theta=4), event-driven with a raised
threshold (theta=6, i.e. tuned to ignore spikes up to 6), event-driven with a cost-matched
cooldown, and cost-matched periodic.
Run from repo root:  python src/spike_sweep.py     (add --plot-only to redraw the figure from the CSV)
Outputs: results/spike_sweep.csv, results/fig2_spike_sweep.png
"""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from phase1_experiment import make_trace, run, match_periodic, match_cooldown, WORKLOADS

N = 30
AMPS = (2, 4, 6, 8, 10, 12, 14)
WL = "default"

import sys
PLOT_ONLY = "--plot-only" in sys.argv          # redraw the figure from results/spike_sweep.csv

rows = []
for a in (() if PLOT_ONLY else AMPS):
    data = [make_trace(s, *WORKLOADS[WL], spike_amp=a) for s in range(N)]
    per = [run(*d, "persistence", window=1) for d in data]
    target = np.mean([x["recs"] for x in per])
    Tm, Cm = match_periodic(target), match_cooldown(data, target)
    pols = {"Persistence": per,
            "Event-driven": [run(*d, "event", window=1) for d in data],
            "Event-driven, theta=6": [run(*d, "event", window=1, thr=6) for d in data],
            "Event + cooldown (matched)": [run(*d, "cooldown", window=1, cool=Cm) for d in data],
            "Periodic (matched)": [run(*d, "periodic", interval=Tm) for d in data]}
    for pn, res in pols.items():
        for seed, r in enumerate(res):
            rows.append(dict(spike_amp=a, policy=pn, seed=seed, matched_T=Tm, matched_cooldown=Cm, **r))
    print("amp", a, "matched T", Tm, "matched cooldown", Cm, flush=True)

df = pd.read_csv("results/spike_sweep.csv") if PLOT_ONLY else pd.DataFrame(rows)
if not PLOT_ONLY: df.to_csv("results/spike_sweep.csv", index=False)
g = df.groupby(["spike_amp", "policy"])[["recs", "false_recs", "sustained_gap", "delay"]].mean().round(2)
print(g.to_string())

style = {"Persistence": ("o", "-"), "Event-driven": ("^", "--"), "Event-driven, theta=6": ("v", "--"),
         "Event + cooldown (matched)": ("P", ":"), "Periodic (matched)": ("s", ":")}
TAG = {"Persistence": "Persistence (Our Work)", "Event-driven": "Event-driven (Baseline)",
       "Event-driven, theta=6": "Event-driven, theta=6 (Baseline)",
       "Event + cooldown (matched)": "Event + cooldown, matched (Baseline)",
       "Periodic (matched)": "Periodic, matched (Baseline)"}
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8))
for pn, (m, ls) in style.items():
    q = g.xs(pn, level="policy")
    axs[0].plot(q.index, q.recs, marker=m, ls=ls, ms=4, label=TAG[pn])
    axs[1].plot(q.index, q.sustained_gap, marker=m, ls=ls, ms=4, label=TAG[pn])
axs[0].set_yscale("log"); axs[0].set_ylabel("Reconciliations (log)")
axs[1].set_ylabel("Sustained gap")
for ax in axs:
    ax.axvline(8, color="gray", lw=0.8, ls="-."); ax.set_xlabel("Spike amplitude (real jump = 8)")
    ax.grid(alpha=.3); ax.set_xticks(AMPS)
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=7, frameon=False)
plt.tight_layout(rect=(0, 0.15, 1, 1)); plt.savefig("results/fig2_spike_sweep.png", dpi=300)
print("Saved results/fig2_spike_sweep.png")
