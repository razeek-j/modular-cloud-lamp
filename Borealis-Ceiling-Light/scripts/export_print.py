"""Export every printed part of BOREALIS, check it, and write the print plan data.

    .venv/bin/python scripts/export_print.py

Writes print/panels/*.stl (print orientation: flange flat on the bed, hem up),
print/test/T1_coupon.stl, print/templates/*.svg (1:1 plywood strip templates),
data/parts.json and data/checks.txt.
"""
import os, sys, json
import numpy as np
import trimesh
import manifold3d as mf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import borealis_design as D
import borealis_mesh as M
import wiring as W
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

LAY = W.layout()

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "print")
for d in ("panels", "test", "templates"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

HOLE_D = 3.6          # for 3.5 mm white pan-head wood screws
HOLE_PITCH = 75.0
HOLE_X = (D.HALF + 1.5 + M.FL) / 2      # mid-flange
PETG = 1.27           # g/cm3
FLOW = 9.0            # mm3/s effective average for PETG on the U1 (estimate)


def to_manifold(V, F):
    return mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32),
                               tri_verts=F.astype(np.uint32)))


def screw_points(bd, a, b, lap_start, lap_end):
    pts = []
    lo = a + 10
    hi = b - (M.LAP + 8 if lap_end else 10)
    if hi <= lo:
        return pts
    n = max(2, int(np.ceil((hi - lo) / HOLE_PITCH)) + 1)
    # 3.5 x 10 mm screws: 2.4 mm flange + 7.6 mm into the 9 mm bottom layer,
    # so they never reach the driver pocket or the 24 V groove in the top layer
    for j, s in enumerate(np.linspace(lo, hi, n)):
        i = int(np.clip(np.searchsorted(bd["s"], s), 0, len(bd["s"]) - 1))
        side = 1 if j % 2 == 0 else -1
        p = bd["xy"][i] + bd["n"][i] * side * HOLE_X
        pts.append((float(p[0]), float(p[1])))
    return pts


def holed(V, F, pts):
    m = to_manifold(V, F)
    for (x, y) in pts:
        c = mf.Manifold.cylinder(M.FT + 2, HOLE_D / 2, HOLE_D / 2, 24).translate([x, y, -M.FT - 0.5])
        m = m - c
    mesh = m.to_mesh()
    return np.array(mesh.vert_properties)[:, :3], np.array(mesh.tri_verts)


def to_print_pose(V):
    """Flip so the flange (z = 0) is on the bed, then turn to the min rectangle."""
    P = V.copy()
    P[:, 1:] = -P[:, 1:]          # 180 deg about x (a rotation, not a mirror)
    size, w, h, ang = M.min_rect(P[:, :2])
    a = np.radians(ang)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    P[:, :2] = P[:, :2] @ R
    P -= P.min(0)
    # centre on a 270 bed
    P[:, :2] += (270 - (P[:, :2].max(0))) / 2
    return P, ang


def check(name, V, F):
    t = trimesh.Trimesh(V, F, process=True)
    ext = t.bounds[1] - t.bounds[0]
    ok = t.is_watertight and t.is_winding_consistent and t.volume > 0 and \
        ext[0] <= 262 and ext[1] <= 262 and ext[2] <= 260
    return t, ext, ok


for f in os.listdir(os.path.join(OUT, "panels")):
    os.remove(os.path.join(OUT, "panels", f))               # no stale parts
parts, lines = [], []
total_vol = 0
board_holes = {k: [] for k in D.BANDS}
for name, bd, a, b, ls, le in M.all_panels():
    V, F = M.panel_solid(bd, a, b, ls, le)
    pts = screw_points(bd, a, b, ls, le)
    board_holes[bd["name"]] += pts
    V, F = holed(V, F, pts)
    P, ang = to_print_pose(V)
    t, ext, ok = check(name, P, F)
    M.write_stl(os.path.join(OUT, "panels", f"{name}.stl"), P, F)
    vol = t.volume / 1000
    total_vol += vol
    parts.append(dict(name=name, band=bd["name"], s0=round(a, 1), s1=round(b, 1),
                      socket_start=bool(ls), tongue_end=bool(le),
                      size_mm=[round(float(e), 1) for e in ext], volume_cm3=round(vol, 1),
                      mass_g=round(vol * PETG), hours_est=round(vol * 1000 / FLOW / 3600, 1),
                      screws=len(pts), ok=bool(ok)))
    lines.append(f"{name}: {'OK ' if ok else 'FAIL'} size {ext.round(1)} vol {vol:.0f} cm3 "
                 f"watertight={t.is_watertight} screws={len(pts)}")
    print(lines[-1])

# ------------------------------------------------------------- test coupon T1
bdA = D.band("R")
i = int(np.argmax(bdA["depth"]))
s0 = bdA["s"][i] - 75
# close both ends of the coupon: rebuild with a local "band" of just this range
sub = {k: (v[(bdA["s"] >= s0) & (bdA["s"] <= s0 + 150)] if isinstance(v, np.ndarray) and v.shape[:1] == bdA["s"].shape else v)
       for k, v in bdA.items()}
sub["s"] = sub["s"] - sub["s"][0]
sub["L"] = float(sub["s"][-1])
sub["rays"] = [(r[0] - s0, r[1], r[2]) for r in bdA["rays"] if s0 < r[0] < s0 + 150]
Vc, Fc = M.panel_solid(sub, 0, sub["L"], False, False)
Vc, Fc = holed(Vc, Fc, screw_points(sub, 0, sub["L"], False, False))
Pc, _ = to_print_pose(Vc)
t, ext, ok = check("T1", Pc, Fc)
M.write_stl(os.path.join(OUT, "test", "T1_coupon.stl"), Pc, Fc)
lines.append(f"T1_coupon: {'OK ' if ok else 'FAIL'} size {ext.round(1)} vol {t.volume/1000:.0f} cm3")
print(lines[-1])
coupon = dict(name="T1_coupon", size_mm=[round(float(e), 1) for e in ext],
              volume_cm3=round(t.volume / 1000, 1), hours_est=round(t.volume / FLOW / 3600, 1))

# ------------------------------------------------------------- the rail
# One continuous rail along the ribbon, two glued layers cut from the same
# outline: 18 mm on top (driver pocket, 24 V groove) and 9 mm below (crown-neon
# groove, flange pilot holes).  Same thickness everywhere; nothing else.
for f in os.listdir(os.path.join(OUT, "templates")):
    os.remove(os.path.join(OUT, "templates", f))           # superseded templates

bd = D.band("R")
rail = Polygon(M.board_outline(bd)).buffer(0)
PK = LAY["pocket"]
FEED = LAY["feed"]
fixings = []
nfix = max(3, int(np.ceil(bd["L"] / 220)) + 1)
for j, s0 in enumerate(np.linspace(40, bd["L"] - 40, nfix)):
    for ds in (0, 20, -20, 40, -40, 60, -60):
        sd = 1 if j % 2 == 0 else -1
        i = int(np.clip(np.searchsorted(bd["s"], s0 + ds), 0, len(bd["s"]) - 1))
        p = bd["xy"][i] + bd["n"][i] * 22 * sd
        if W.groove_clear(p, LAY, 4.5)[0] and not W.in_pocket(p, LAY, 10)[0]:
            fixings.append(p)
            break
# two extra fixings just beyond the pocket ends, on the centreline side walls
for u in (-1, 1):
    fixings.append(PK["centre"] + PK["t"] * u * (W.POCKET_L / 2 + 25) + PK["n"] * 22)

mn = np.array(rail.bounds[:2]) - 30
mx = np.array(rail.bounds[2:]) + 30
SW, SH = mx - mn
fits_sheet = (SW <= 2440 and SH <= 1220) or (SW <= 1220 and SH <= 2440)


def svg_doc(title, body, mirror):
    """mirror=False: seen from ABOVE (ceiling side). True: seen from BELOW."""
    def f(p):
        x = (mx[0] - p[0]) if mirror else (p[0] - mn[0])
        return x, mx[1] - p[1]
    def poly(P, **kw):
        a = " ".join(f"{f(p)[0]:.2f},{f(p)[1]:.2f}" for p in P)
        attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
        return f'<polygon points="{a}" fill="none" {attrs}/>'
    def line(P, **kw):
        a = " ".join(f"{f(p)[0]:.2f},{f(p)[1]:.2f}" for p in P)
        attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
        return f'<polyline points="{a}" fill="none" {attrs}/>'
    def circ(p, r, **kw):
        attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
        return f'<circle cx="{f(p)[0]:.2f}" cy="{f(p)[1]:.2f}" r="{r}" fill="none" {attrs}/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SW:.1f}mm" height="{SH:.1f}mm" '
            f'viewBox="0 0 {SW:.1f} {SH:.1f}">\n<title>{title}</title>\n' + "\n".join(body(poly, line, circ)) + "\n</svg>")


def top_body(poly, line, circ):
    out = [poly(np.array(rail.exterior.coords), stroke="black", stroke_width=0.6),
           poly(PK["rect"], stroke="black", stroke_width=0.6),
           line(FEED["groove"], stroke="#f39c12", stroke_width=W.GROOVE_W, stroke_opacity=0.35, stroke_linecap="round"),
           line(FEED["groove"], stroke="#d35400", stroke_width=0.4),
           circ(FEED["xy"], W.WIRE_HOLE / 2, stroke="blue", stroke_width=0.6)]
    out += [circ(p, 2.75, stroke="green", stroke_width=0.5) for p in fixings]
    out.append(f'<text x="12" y="16" font-size="10" font-family="sans-serif">BOREALIS rail, TOP layer, 18 mm ply, 1:1, seen from ABOVE (ceiling side). '
               f'black: cut outline and the {W.POCKET_L:.0f} x {W.POCKET_W:.0f} driver pocket (through this layer). orange: rout the 24 V groove '
               f'{W.GROOVE_W:.0f} wide x {W.GROOVE_D:.0f} deep on this face. blue: {W.WIRE_HOLE:.0f} mm feed hole. green: {len(fixings)} ceiling fixings 5.5 mm.</text>')
    return out


def bottom_body(poly, line, circ):
    out = [poly(np.array(rail.exterior.coords), stroke="black", stroke_width=0.6),
           line(bd["xy"][::4], stroke="#888", stroke_width=0.4, stroke_dasharray="4 3"),
           circ(FEED["xy"], W.WIRE_HOLE / 2, stroke="blue", stroke_width=0.6),
           poly(PK["rect"], stroke="#8e44ad", stroke_width=0.4, stroke_dasharray="8 3 2 3")]
    out += [circ(p, 1.0, stroke="red", stroke_width=0.4) for p in board_holes["R"]]
    out += [circ(p, 5.0, stroke="green", stroke_width=0.5) for p in fixings]
    out.append(f'<text x="12" y="16" font-size="10" font-family="sans-serif">BOREALIS rail, BOTTOM layer, 9 mm ply, 1:1, seen from BELOW (curtain side). '
               f'black: cut outline. dashed grey: rout the 6.5 x 4 mm crown-neon groove. red: {len(board_holes["R"])} flange pilot holes 2 mm. '
               f'blue: {W.WIRE_HOLE:.0f} mm feed hole. green: ceiling fixings, countersunk on this face. purple: driver pocket above (do not cut).</text>')
    return out


T = os.path.join(OUT, "templates")
open(os.path.join(T, "rail_top_18mm.svg"), "w").write(svg_doc("BOREALIS rail - top layer", top_body, False))
open(os.path.join(T, "rail_bottom_9mm.svg"), "w").write(svg_doc("BOREALIS rail - bottom layer", bottom_body, True))

rail_info = dict(
    layers_mm=[W.TOP_T, W.LOW_T], width_mm=2 * M.BOARD_W, size_mm=[round(float(SW - 60)), round(float(SH - 60))],
    fits_2440x1220_sheet=bool(fits_sheet), area_m2=round(rail.area / 1e6, 3),
    mass_kg_est=round(rail.area * M.BOARD_T * 1e-9 * 600, 2), ceiling_fixings=len(fixings),
    pocket=dict(size_mm=[W.POCKET_L, W.POCKET_W, W.TOP_T], s_mm=[round(PK["s0"]), round(PK["s1"])],
                from_visual_centre_mm=[round(float(v)) for v in (PK["centre"] - PK["layout_centre"])],
                rule="the ceiling cable must come down inside the pocket"),
    feed=dict(end=FEED["end"], groove_mm=round(FEED["length"])),
)
print("rail", json.dumps(rail_info, indent=1))

# ------------------------------------------------------------- neon runs
neon = {}
for k in D.BANDS:
    bd = D.band(k)
    run = bd["L"] - 2 * (M.END_WALL + 8)
    neon[k] = dict(hem_mm=round(run), crown_mm=round(run),
                   min_radius_mm=round(1 / np.abs(bd["kappa"][3:-3]).max()))

summary = dict(panels=len(parts), all_ok=all(p["ok"] for p in parts),
               total_volume_cm3=round(total_vol), total_mass_kg=round(total_vol * PETG / 1000, 2),
               total_hours_est=round(sum(p["hours_est"] for p in parts)),
               screws=sum(p["screws"] for p in parts), neon=neon, coupon=coupon,
               rail=rail_info)
json.dump(dict(summary=summary, parts=parts), open(os.path.join(ROOT, "data", "parts.json"), "w"), indent=1)
open(os.path.join(ROOT, "data", "checks.txt"), "w").write("\n".join(lines) + "\n\n" + json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
