"""BOREALIS - power built into the rail (pure numpy; also used inside Blender).

The ceiling has ONE cable and no void.  BOREALIS is one continuous ribbon on
one continuous plywood rail, so the power needs no extra parts:

  * The rail is two glued layers cut along the ribbon: 18 mm on top (against the
    ceiling) and 9 mm below.  Its thickness is the same everywhere.
  * Where the ribbon runs straight through the middle, the 18 mm top layer has a
    400 x 34 mm through-pocket.  The slim driver lies in it, and the ceiling
    cable drops straight in from above.  Nothing shows from below or the side.
  * A 24 V groove in the top face runs along the rail from the pocket to the
    nearer ribbon end.  There, a hole takes the leads down to the one hem neon
    and the one crown neon.  Each neon is a single unspliced run.
"""
import numpy as np
import borealis_design as D
import borealis_mesh as M

TOP_T, LOW_T = 18.0, 9.0            # rail = 18 mm ply (pocket layer) + 9 mm ply
POCKET_L, POCKET_W = 400.0, 34.0    # driver <= 320 x 30 x 18 plus cable slack
GROOVE_W, GROOVE_D = 10.0, 5.0      # 24 V groove in the top face
WIRE_HOLE = 12.0
FEED_OFF = M.END_WALL + 4           # feed hole centre from the ribbon end
MAX_SAG = 2.5                       # a straight driver needs a straight rail


def at(bd, s):
    return int(np.clip(np.searchsorted(bd["s"], s), 0, len(bd["s"]) - 1))


def find_pocket(bd):
    """Straightest 400 mm stretch, nearest to the visual centre."""
    c = (bd["xy"].min(0) + bd["xy"].max(0)) / 2
    best = None
    for s0 in np.arange(150, bd["L"] - POCKET_L - 150, 5.0):
        m = (bd["s"] >= s0) & (bd["s"] <= s0 + POCKET_L)
        P = bd["xy"][m]
        t = (P[-1] - P[0]) / np.linalg.norm(P[-1] - P[0])
        n = np.array([-t[1], t[0]])
        off = (P - P[0]) @ n
        sag = off.max() - off.min()
        if sag > MAX_SAG:
            continue
        d = np.linalg.norm(P.mean(0) - c)
        if best is None or d < best[0]:
            best = (d, s0, t, n, P[0] + n * (off.max() + off.min()) / 2)
    assert best, "no straight stretch for the driver - straighten the middle run"
    d, s0, t, n, p0 = best
    a = p0
    b = p0 + t * POCKET_L
    h = POCKET_W / 2
    rect = np.array([a + n * h, b + n * h, b - n * h, a - n * h])
    return dict(s0=float(s0), s1=float(s0 + POCKET_L), rect=rect, t=t, n=n,
                centre=(a + b) / 2, layout_centre=c, offset=float(d))


def path(bd, s_from, s_to):
    a, b = sorted((s_from, s_to))
    idx = np.where((bd["s"] >= a) & (bd["s"] <= b))[0]
    p = bd["xy"][idx]
    return p if s_from <= s_to else p[::-1]


def layout():
    bd = D.band("R")
    pk = find_pocket(bd)
    to_start = pk["s0"] - FEED_OFF
    to_end = bd["L"] - FEED_OFF - pk["s1"]
    if to_start <= to_end:
        feed = dict(end="start", s=FEED_OFF, groove=path(bd, pk["s0"], FEED_OFF), length=to_start)
    else:
        feed = dict(end="end", s=bd["L"] - FEED_OFF, groove=path(bd, pk["s1"], bd["L"] - FEED_OFF),
                    length=to_end)
    feed["xy"] = bd["xy"][at(bd, feed["s"])]
    return dict(band=bd, pocket=pk, feed=feed)


def groove_clear(P, lay, r, clear=2.0):
    """True where a hole of radius r keeps `clear` of wood to the groove."""
    P = np.atleast_2d(P)
    g = lay["feed"]["groove"]
    a, b = g[:-1], g[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-9)
    t = np.clip(((P[:, None] - a[None]) * ab[None]).sum(2) / L2[None], 0, 1)
    d = np.linalg.norm(P[:, None] - (a[None] + t[..., None] * ab[None]), axis=2).min(1)
    return d > GROOVE_W / 2 + r + clear


def in_pocket(P, lay, margin=0.0):
    pk = lay["pocket"]
    q = np.atleast_2d(P) - pk["centre"]
    return (np.abs(q @ pk["t"]) < POCKET_L / 2 + margin) & (np.abs(q @ pk["n"]) < POCKET_W / 2 + margin)


if __name__ == "__main__":
    lay = layout()
    pk, f = lay["pocket"], lay["feed"]
    print(f"pocket s {pk['s0']:.0f}-{pk['s1']:.0f}, centre {pk['centre'].round()}, "
          f"{pk['offset']:.0f} mm from the visual centre {pk['layout_centre'].round()}")
    print(f"feed at the ribbon {f['end']} (s {f['s']:.0f}), 24 V groove {f['length']:.0f} mm")
