"""BOREALIS - solid curtain panels (pure numpy; also used inside Blender).

Each panel is one closed, watertight solid: a hollow U-section (two skins and a
closed hem) lofted along the plan curve, with
  * a 13 mm screw flange at the ceiling (printed first, flat on the bed),
  * ray grooves thinning the outer face of both skins,
  * 14 mm half-lap tongues at the seams (skin and hem split into halves),
so neighbouring panels nest into each other with constant wall thickness.
"""
import numpy as np
import borealis_design as D

FL = 15.0      # flange half-width from the curtain centre
FT = 2.4       # flange thickness
LAP = 14.0     # lap length along the path
CLR = 0.12     # clearance on the inner tongue
NZ = 64        # points down each skin face
NB = 7         # points across the hem
BED = 255.0    # usable square on the Snapmaker U1 (270 mm bed, margin)
MAX_LEN = 320.0
END_WALL = 6.0  # closed end wall thickness at each band end


# ---------------------------------------------------------------- splitting
def min_rect(xy):
    best = None
    for a in np.radians(np.arange(0, 180, 1.0)):
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        q = xy @ R
        w, h = q.max(0) - q.min(0)
        if best is None or max(w, h) < best[0]:
            best = (max(w, h), w, h, np.degrees(a))
    return best


def footprint(bd, i0, i1):
    xy, n = bd["xy"][i0:i1 + 1], bd["n"][i0:i1 + 1]
    return np.vstack([xy + n * FL, xy - n * FL])


def split_band(bd):
    """Greedy cuts: each panel as long as possible inside the bed square."""
    s, L = bd["s"], bd["L"]
    cuts, start = [0.0], 0.0
    while L - start > 1e-6:
        lo, hi = start + 40, min(L, start + MAX_LEN)
        if fits(bd, start - LAP / 2, hi + LAP / 2):
            end = hi
        else:
            for _ in range(30):
                mid = (lo + hi) / 2
                if fits(bd, start - LAP / 2, mid + LAP / 2):
                    lo = mid
                else:
                    hi = mid
            end = lo
        if L - end < 60:           # avoid a stub at the end
            end = L if fits(bd, start - LAP / 2, L) else (start + L) / 2
        # nudge the cut so it falls midway between two rays
        if end < L:
            ray_s = np.array([r[0] for r in bd["rays"]])
            gaps = (ray_s[1:] + ray_s[:-1]) / 2
            ok = gaps[(gaps < end) & (gaps > end - 25)]
            if len(ok):
                end = ok.max()
        cuts.append(float(end))
        start = end
    return cuts


def fits(bd, a, b):
    s = bd["s"]
    i0, i1 = np.searchsorted(s, max(a, 0)), np.searchsorted(s, min(b, s[-1])) - 1
    i1 = max(i1, i0 + 1)
    return min_rect(footprint(bd, i0, i1))[0] <= BED


# ---------------------------------------------------------------- sections
def section_arrays(bd, idx, zone_start, zone_end, flange, closed=None):
    """Outer and inner contours (local x, z) for path samples idx."""
    h = bd["depth"][idx]
    m = len(idx)
    v = np.linspace(0, 1, NZ)
    z0 = -(FT + 1.5)
    up_out = None
    # skin faces
    z_out = z0 + (-(h[:, None]) - z0) * v[None, :]                 # m x NZ
    z_in = z0 + (-(h[:, None] - D.HEM_CAP) - z0) * v[None, :]
    up = (z_out + h[:, None]) / h[:, None]                          # 0 hem .. 1 top
    g = np.zeros((m, NZ))
    bd_sub = dict(s=bd["s"][idx], depth=h, rays=bd["rays"])
    for (sc, w, reach) in bd["rays"]:
        across = np.clip(1 - ((bd_sub["s"][:, None] - sc) / (w / 2)) ** 2, 0, 1) ** 0.5
        along = np.clip((reach - up) / 0.18, 0, 1)
        start = np.clip((up - 0.09) / 0.04, 0, 1)
        top = np.clip((-z_out - 8) / 6, 0, 1)                      # keep the root solid
        g = np.maximum(g, D.GROOVE * across * along * start * top)

    out = np.full(m, D.HALF)
    inn = np.full(m, D.GAP / 2)
    hem_out = -h.copy()
    hem_in = -h + D.HEM_CAP
    mid = D.GAP / 2 + D.SKIN / 2
    # start lap: keep the OUTER half (socket)
    inn = np.where(zone_start, mid, inn)
    hem_in = np.where(zone_start, -h + D.HEM_CAP / 2, hem_in)
    # end lap: keep the INNER half (tongue)
    out = np.where(zone_end, mid - CLR, out)
    hem_out = np.where(zone_end, -h + D.HEM_CAP / 2 + CLR, hem_out)
    g = np.where((zone_start | zone_end)[:, None], 0.0, g)
    if closed is not None:                      # solid end walls at band ends
        inn = np.where(closed, 0.05, inn)
        g = np.where(closed[:, None], 0.0, g)
    z_out[:, -1] = hem_out
    z_in[:, -1] = hem_in

    fl = np.where(flange, FL, out)
    # outer contour (+ side, top -> hem)
    O_top = [np.column_stack([fl, np.zeros(m)]),
             np.column_stack([fl, np.full(m, -FT)]),
             np.column_stack([np.where(flange, out + 1.5, out), np.where(flange, -FT, -FT + 0.0)])]
    I_top = [np.column_stack([inn, np.zeros(m)]),
             np.column_stack([inn, np.full(m, -0.8)]),
             np.column_stack([inn, np.full(m, -1.6)])]
    # avoid a duplicate point for flange-less samples
    O_top[1][:, 1] = np.where(flange, -FT, -0.8)
    O_top[2][:, 1] = np.where(flange, -FT, -1.6)
    O_face = np.stack([out[:, None] - g, z_out], axis=-1)           # m x NZ x 2
    I_face = np.stack([np.repeat(inn[:, None], NZ, 1), z_in], axis=-1)
    xs = np.linspace(1, -1, NB + 2)[1:-1]
    O_bot = np.stack([out[:, None] * xs[None, :], np.repeat(hem_out[:, None], NB, 1)], -1)
    I_bot = np.stack([inn[:, None] * xs[None, :], np.repeat(hem_in[:, None], NB, 1)], -1)

    def side(top, face, bot):
        plus = np.concatenate([np.stack(top, 1), face], 1)
        minus = plus[:, ::-1].copy()
        minus[..., 0] *= -1
        # minus side uses its own copy of the grooves (mirror) - same pattern
        return np.concatenate([plus, bot, minus], 1)

    return side(O_top, O_face, O_bot), side(I_top, I_face, I_bot)


def panel_solid(bd, a, b, lap_start, lap_end, flange_cut=True):
    """Watertight solid for path range [a, b].  Returns (V (N,3) mm, F (M,3))."""
    s = bd["s"]
    i0 = int(np.searchsorted(s, a))
    i1 = int(np.searchsorted(s, b, side="right")) - 1
    idx = np.arange(i0, i1 + 1)
    ss = s[idx]
    zs = lap_start & (ss < a + LAP)
    ze = lap_end & (ss > b - LAP)
    flange = ~ze
    closed = ((ss < END_WALL) | (ss > bd["L"] - END_WALL))
    O, I = section_arrays(bd, idx, zs, ze, flange, closed)
    M = O.shape[1]
    ring = np.concatenate([O, I[:, ::-1]], 1)                       # m x 2M x 2
    xy, n = bd["xy"][idx], bd["n"][idx]
    P = xy[:, None, :] + n[:, None, :] * ring[..., :1]
    V = np.concatenate([P, ring[..., 1:2]], -1).reshape(-1, 3)
    m, R = len(idx), 2 * M
    F = []
    k = np.arange(R)
    k2 = (k + 1) % R
    for i in range(m - 1):
        a0, b0 = i * R, (i + 1) * R
        F.append(np.column_stack([a0 + k, a0 + k2, b0 + k2]))
        F.append(np.column_stack([a0 + k, b0 + k2, b0 + k]))
    # caps: strip between O[j] (= ring j) and I[j] (= ring R-1-j)
    for base, flip in ((0, True), ((m - 1) * R, False)):
        j = np.arange(M - 1)
        o0, o1 = base + j, base + j + 1
        i0_, i1_ = base + R - 1 - j, base + R - 2 - j
        t1 = np.column_stack([o0, o1, i1_])
        t2 = np.column_stack([o0, i1_, i0_])
        T = np.vstack([t1, t2])
        F.append(T[:, ::-1] if flip else T)
    return V, np.vstack(F)[:, ::-1].copy()   # outward normals


def write_stl(path, V, F):
    tri = V[F]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1)[:, None], 1e-12)
    data = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    data["n"], data["v"] = nrm, tri
    with open(path, "wb") as f:
        f.write(b"BOREALIS ceiling light".ljust(80, b" "))
        f.write(np.uint32(len(F)).tobytes())
        f.write(data.tobytes())


def all_panels():
    """[(name, band, a, b, lap_start, lap_end)] for every printed panel."""
    out = []
    for k in D.BANDS:
        bd = D.band(k)
        cuts = split_band(bd)
        for j in range(len(cuts) - 1):
            a = cuts[j] - (LAP / 2 if j > 0 else 0)
            b = cuts[j + 1] + (LAP / 2 if j < len(cuts) - 2 else 0)
            out.append((f"{k}{j + 1:02d}", bd, a, b, j > 0, j < len(cuts) - 2))
    return out


# ---------------------------------------------------------------- mounting strip
BOARD_W = 28.0   # half-width of the plywood mounting strip
BOARD_T = 27.0   # two glued layers: 18 mm (driver pocket) + 9 mm
BOARD_EXT = 18.0  # strip runs past the curtain ends


def board_outline(bd, w=BOARD_W, ext=BOARD_EXT, n_end=24):
    """Closed outline of the mounting strip: offset both sides + round ends."""
    xy, n, t = bd["xy"], bd["n"], bd["t"]
    p0 = xy[0] - t[0] * ext
    p1 = xy[-1] + t[-1] * ext
    path = np.vstack([p0, xy, p1])
    nn = np.vstack([n[0], n, n[-1]])
    left, right = path + nn * w, path - nn * w
    a = np.linspace(0, np.pi, n_end)[1:-1]
    ang1 = np.arctan2(n[-1, 1], n[-1, 0])
    cap1 = p1 + w * np.column_stack([np.cos(ang1 - a), np.sin(ang1 - a)])
    ang0 = np.arctan2(-n[0, 1], -n[0, 0])
    cap0 = p0 + w * np.column_stack([np.cos(ang0 - a), np.sin(ang0 - a)])
    return np.vstack([left, cap1, right[::-1], cap0])
