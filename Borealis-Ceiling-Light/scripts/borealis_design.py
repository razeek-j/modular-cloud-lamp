"""BOREALIS - the design definition (pure numpy, also runs inside Blender).

Three aurora "curtains" hang from the ceiling. Each curtain is a hollow,
double-skinned PETG fin that follows a free plan curve (no centre, no symmetry).
A side-bend LED neon strip lies in the closed hem of every curtain and shines UP
into the cavity, so each curtain is brightest at its lower border and fades
toward the ceiling - the same way a real aurora has a bright lower edge and
rays that dissolve upward.  Vertical "rays" are grooves where the outer skin
is thinned (thinner PETG = brighter streak).

Units: millimetres.  x = long axis of the room, y = across, z = down is negative
(the ceiling plane is z = 0).
"""
import numpy as np

# ----------------------------------------------------------------- materials
SKIN = 2.2          # skin thickness - lithophane base
GAP = 8.0           # cavity width (neon flex is 6 x 12 mm)
HALF = GAP / 2 + SKIN   # half thickness of the curtain = 6.2 -> 12.4 mm total
GROOVE = 1.4        # ray groove depth (skin goes 2.2 -> 0.8: bright ray)
HEM_CAP = 1.6       # closed bottom
NEON_W, NEON_H = 6.0, 12.0
NEON_MIN_R = 70.0   # buy a 6x12 side-bend neon rated <= 70 mm bend radius
TOP_GRIP = 22.0     # top of curtain hidden in the ceiling rail
DS = 2.0            # sampling step along the path

# ----------------------------------------------------------------- the bands
# ONE continuous ribbon (one neon strip, one rail), the way a real auroral arc
# is one curtain with folds.  It opens with a curl at the top left, sweeps right
# and throws an S-fold (two 85-90 mm lobes, drawn as circle arcs so the neon can
# follow), turns down at the right, runs back straight through the middle (the
# driver hides inside the rail here), pleats deep at the left and runs out along
# the bottom.  The ends are at opposite corners, so nothing wraps a centre.
BANDS = {
    "R": dict(
        pts=[(-700, 230), (-640, 330), (-480, 370), (-280, 350), (-90, 405),
             (100, 432), (200, 427), (264, 401), (290, 337), (264, 273),
             (200, 247), (110, 250), (50, 225), (25, 165), (50, 105),
             (110, 80), (260, 85), (420, 135), (560, 158), (680, 155),
             (744, 129), (770, 65), (744, 1), (680, -25), (590, -35),
             (470, -42), (320, -52), (150, -64), (-20, -76), (-170, -40),
             (-290, 50), (-390, 120), (-490, 100), (-545, 10), (-510, -90),
             (-440, -175), (-330, -245), (-150, -275), (30, -315), (220, -290),
             (390, -245), (550, -270), (680, -240), (740, -170)],
        depth=[(0.00, 42), (0.08, 85), (0.16, 120), (0.24, 168), (0.32, 140),
               (0.40, 110), (0.45, 150), (0.52, 100), (0.60, 120), (0.68, 172),
               (0.76, 135), (0.86, 95), (0.94, 75), (1.00, 40)],
        ray_seed=11),
}


# ----------------------------------------------------------------- splines
def catmull_rom(pts, n_per=60, alpha=0.5):
    """Centripetal Catmull-Rom through all points (ends extrapolated)."""
    P = np.asarray(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + np.linalg.norm(p1 - p0) ** alpha
        t2 = t1 + np.linalg.norm(p2 - p1) ** alpha
        t3 = t2 + np.linalg.norm(p3 - p2) ** alpha
        t = np.linspace(t1, t2, n_per, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-2][None])
    return np.vstack(out)


def smooth(xy, passes=500):
    """Light Laplacian smoothing (ends fixed) to remove any C2 kinks."""
    q = xy.copy()
    for _ in range(passes):
        q[1:-1] = 0.25 * q[:-2] + 0.5 * q[1:-1] + 0.25 * q[2:]
    return q


def resample(xy, ds=DS):
    seg = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = int(np.ceil(s[-1] / ds)) + 1
    si = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(si, s, xy[:, 0]), np.interp(si, s, xy[:, 1])]), si


def interp_profile(ctrl, u):
    """Smooth 1D Catmull-Rom of (fraction, value) control points."""
    c = np.asarray(ctrl, float)
    dense = catmull_rom(c, n_per=200, alpha=0.0)
    order = np.argsort(dense[:, 0])
    return np.interp(u, dense[order, 0], dense[order, 1])


def frames(xy):
    d = np.gradient(xy, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.column_stack([-d[:, 1], d[:, 0]])
    dd = np.gradient(d, axis=0)
    ds = np.linalg.norm(np.gradient(xy, axis=0), axis=1)
    kappa = (d[:, 0] * dd[:, 1] - d[:, 1] * dd[:, 0]) / ds
    return d, n, kappa


def rays(L, seed, depth):
    """Ray grooves: irregular spacing, each with its own width and reach."""
    rng = np.random.default_rng(seed)
    out, s = [], rng.uniform(10, 25)
    while s < L - 10:
        w = rng.choice([rng.uniform(2.5, 5.0), rng.uniform(6, 10), rng.uniform(14, 24)],
                       p=[0.6, 0.3, 0.1])            # groove width (mm)
        reach = rng.uniform(0.3, 0.95)               # fraction of the depth
        out.append((s, w, reach))
        # clustered spacing: rays bunch and thin out like real curtains
        s += rng.choice([rng.uniform(9, 16), rng.uniform(18, 34), rng.uniform(40, 70)],
                        p=[0.45, 0.4, 0.15])
    return out


def band(name):
    b = BANDS[name]
    xy, _ = resample(catmull_rom(b["pts"]))
    xy, s = resample(smooth(xy))
    t, n, k = frames(xy)
    L = s[-1]
    h = interp_profile(b["depth"], s / L)
    return dict(name=name, xy=xy, s=s, t=t, n=n, kappa=k, L=L, depth=h,
                rays=rays(L, b["ray_seed"], h))


def groove_depth(bd, z):
    """Groove depth (mm) on the outer face at every path sample and height z
    (z negative, measured from the ceiling).  Shape: smooth across width,
    tapering out over the top of its reach."""
    s = bd["s"][:, None]
    h = bd["depth"][:, None]
    up = (z[None, :] + h) / h          # 0 at the hem, 1 at the ceiling
    g = np.zeros((len(bd["s"]), len(z)))
    for (sc, w, reach) in bd["rays"]:
        across = np.clip(1 - ((s - sc) / (w / 2)) ** 2, 0, 1) ** 0.5
        along = np.clip((reach - up) / 0.18, 0, 1)      # fade over 18 % of depth
        start = np.clip((up - 0.09) / 0.04, 0, 1)       # leave the hem band solid
        g = np.maximum(g, GROOVE * across * along * start)
    return g


if __name__ == "__main__":
    for k in BANDS:
        bd = band(k)
        rmin = 1 / np.max(np.abs(bd["kappa"][3:-3]))
        print(f"{k}: length {bd['L']:.0f} mm, depth {bd['depth'].min():.0f}-{bd['depth'].max():.0f},"
              f" min plan radius {rmin:.0f} mm, rays {len(bd['rays'])}")
    allxy = np.vstack([band(k)["xy"] for k in BANDS])
    print("footprint", allxy.min(0).round(), allxy.max(0).round())
