import sys, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, "scripts"); import borealis_design as D
fig, ax = plt.subplots(2, 1, figsize=(14, 10))
for k in D.BANDS:
    b = D.band(k); r = 1/np.maximum(np.abs(b["kappa"]), 1e-6)
    sc = ax[0].scatter(b["xy"][:,0], b["xy"][:,1], c=np.clip(r,0,300), s=3, cmap="viridis")
    bad = r < D.NEON_MIN_R
    ax[0].scatter(b["xy"][bad,0], b["xy"][bad,1], c="r", s=8)
    for p in D.BANDS[k]["pts"]: ax[0].plot(*p, "k+")
    ax[0].text(*b["xy"][0], k, fontsize=14)
    ax[1].plot(b["s"], -b["depth"], label=k)
ax[0].set_aspect("equal"); plt.colorbar(sc, ax=ax[0], label="plan radius (clip 300)")
ax[1].legend(); ax[1].set_xlabel("arc length"); ax[1].set_ylabel("hem z")
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=80)
