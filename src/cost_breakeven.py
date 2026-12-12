"""
Cost-weighted comparison: when is persistence the better choice overall?
Per-run cost  J(alpha) = sustained_gap + alpha * actions / H,
where `actions` are migrations (Phase 2, EdgeSimPy) or reconciliations (Phase 1), H is the number
of measured ticks, and alpha is the price of one action in units of (gap x ticks): alpha = 50 means
one migration is as bad as running 50 ticks with the stored state one demand unit off.
For each comparison the break-even alpha* = (G_pers - G_other) / ((A_other - A_pers) / H) is reported
with a 95% bootstrap CI over paired seeds. Persistence has the lower cost for every alpha > alpha*;
"dominates" means it is better for every alpha >= 0 (lower gap and no more actions); for baselines
matched to the same action count (difference < 2%) alpha* is not defined and the gap decides.
Run from repo root after the experiments:  python src/cost_breakeven.py
Output: results/breakeven.csv
"""
import numpy as np, pandas as pd

rng = np.random.default_rng(0)

def breakeven(a, b, act, H):
    dG = a.sustained_gap.values - b.sustained_gap.values          # persistence minus other
    dA = (b[act].values - a[act].values) / H                       # actions saved per tick
    def ratio(ix): return dG[ix].mean() / dA[ix].mean() if dA[ix].mean() != 0 else np.inf
    est = ratio(np.arange(len(dG)))
    boots = [ratio(rng.integers(0, len(dG), len(dG))) for _ in range(5000)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    if abs(dA.mean() * H) < 0.02 * b[act].mean():                  # cost-matched baselines: alpha* is meaningless
        verdict = "persistence better at matched cost" if dG.mean() < 0 else "other better at matched cost"
        est = lo = hi = np.nan
    elif dG.mean() <= 0 and dA.mean() >= 0: verdict = "persistence dominates"
    elif dG.mean() >= 0 and dA.mean() <= 0: verdict = "other dominates"
    else: verdict = "persistence better if alpha > alpha*" if dA.mean() > 0 else "persistence better if alpha < alpha*"
    return dict(gap_diff=round(dG.mean(), 3), actions_saved=round(dA.mean() * H, 1),
                alpha_star=round(est, 1), ci_lo=round(lo, 1), ci_hi=round(hi, 1), verdict=verdict)

rows = []
e = pd.read_csv("results/edgesimpy_results.csv")
for wl in e.workload.unique():
    a = e[(e.workload == wl) & (e.policy == "persistence")].sort_values("seed")
    for comp in ("event", "cooldown_matched", "periodic_matched"):
        b = e[(e.workload == wl) & (e.policy == comp)].sort_values("seed")
        rows.append(dict(phase="EdgeSimPy", actions="migrations", workload=wl, vs=comp,
                         **breakeven(a, b, "migrations", a.ticks_measured.mean())))
p = pd.read_csv("results/final_raw.csv")
for wl in p.workload.unique():
    a = p[(p.workload == wl) & (p.policy == "Persistence (proposed)")].sort_values("seed")
    for comp in ("Event raw", "Event cooldown matched", "Periodic matched"):
        b = p[(p.workload == wl) & (p.policy == comp)].sort_values("seed")
        rows.append(dict(phase="Phase 1", actions="reconciliations", workload=wl, vs=comp,
                         **breakeven(a, b, "recs", 1000)))
df = pd.DataFrame(rows); df.to_csv("results/breakeven.csv", index=False); print(df.to_string(index=False))
