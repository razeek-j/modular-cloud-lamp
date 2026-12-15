"""Build the BOREALIS scene in Blender and render the review views.

Run:  Blender -b -P scripts/blender_scene.py -- [--quick] [--save] [--views a,b] [--colour aurora]
Light is physical: the only lamp emitters are the neon strips modelled in the
hems.  PETG is a translucent surface with volume absorption inside the solid, so
thinner places (ray grooves) really let more light through.
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import borealis_design as D
import borealis_mesh as M

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "--quick" in argv
SAVE = "--save" in argv
VIEWS = None
COLOUR = "warm"
for i, a in enumerate(argv):
    if a == "--views": VIEWS = argv[i + 1].split(",")
    if a == "--colour": COLOUR = argv[i + 1]
ROOT = os.path.dirname(HERE)
S = 0.001  # mm -> m

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene


def mesh_obj(name, V, F, mat):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", (V * S).astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    me.materials.append(mat)
    return ob


def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


# ---------------------------------------------------------------- materials
petg, nt, out = node_mat("PETG milky")
dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs[0].default_value = (0.92, 0.9, 0.86, 1)
tra = nt.nodes.new("ShaderNodeBsdfTranslucent"); tra.inputs[0].default_value = (0.97, 0.95, 0.9, 1)
glo = nt.nodes.new("ShaderNodeBsdfGlossy"); glo.inputs["Roughness"].default_value = 0.35
mix = nt.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.62
mix2 = nt.nodes.new("ShaderNodeMixShader"); mix2.inputs[0].default_value = 0.04
nt.links.new(dif.outputs[0], mix.inputs[1]); nt.links.new(tra.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], mix2.inputs[1]); nt.links.new(glo.outputs[0], mix2.inputs[2])
nt.links.new(mix2.outputs[0], out.inputs["Surface"])
vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
vol.inputs["Color"].default_value = (0.55, 0.5, 0.42, 1)
vol.inputs["Density"].default_value = 1000.0     # per metre: 2.2 mm -> 11 %, 0.8 mm -> 45 % (lithophane-like)
nt.links.new(vol.outputs[0], out.inputs["Volume"])

def prism(name, outline, z0, z1):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x * S, y * S, z0 * S)) for x, y in outline]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in r["geom"]:
        if isinstance(v, bmesh.types.BMVert): v.co.z += (z1 - z0) * S
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scn.collection.objects.link(ob)
    me.materials.append(wall)
    bev = ob.modifiers.new("bevel", "BEVEL"); bev.width = 0.002; bev.segments = 2
    return ob


# two neon runs per curtain: HEM (shines up) and CROWN (at the ceiling, shines down)
NEON_COL = {"warm": [(1.0, 0.72, 0.42), (1.0, 0.72, 0.42)],
            "aurora": [(0.2, 1.0, 0.42), (0.62, 0.18, 1.0)]}[COLOUR]
NEON_PWR = {"warm": [900.0, 420.0], "aurora": [900.0, 1100.0]}[COLOUR]
neon_mats = []
for j, nm in enumerate(["Neon hem", "Neon crown"]):
    m_, nt, out = node_mat(nm)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*NEON_COL[j], 1)
    em.inputs[1].default_value = NEON_PWR[j]
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    neon_mats.append(m_)

wall, nt, out = node_mat("Ceiling paint")
d2 = nt.nodes.new("ShaderNodeBsdfDiffuse"); d2.inputs[0].default_value = (0.8, 0.79, 0.77, 1)
nt.links.new(d2.outputs[0], out.inputs["Surface"])

floor, nt, out = node_mat("Room")
d3 = nt.nodes.new("ShaderNodeBsdfDiffuse"); d3.inputs[0].default_value = (0.35, 0.3, 0.26, 1)
nt.links.new(d3.outputs[0], out.inputs["Surface"])

# ---------------------------------------------------------------- geometry
lamp_objs = []
for k in D.BANDS:
    bd = D.band(k)
    V, F = M.panel_solid(bd, 0, bd["L"], False, False)
    lamp_objs.append(mesh_obj(f"Curtain_{k}", V, F, petg))
    # neon: 6 x 12 box on the hem floor, following the path
    s, h = bd["s"], bd["depth"]
    keep = np.where((s > M.END_WALL + 8) & (s < bd["L"] - M.END_WALL - 8))[0]
    ring = np.array([[-3, 0], [3, 0], [3, 12], [-3, 12]], float)
    for which, mat in (("hem", neon_mats[0]), ("crown", neon_mats[1])):
        P = []
        for i in keep:
            base = (-h[i] + D.HEM_CAP + 0.3) if which == "hem" else -13.0
            for (x, z) in ring:
                p = bd["xy"][i] + bd["n"][i] * x
                P.append((p[0], p[1], base + z))
        P = np.array(P)
        R, m = 4, len(keep)
        Fq = []
        for i in range(m - 1):
            for j in range(R):
                Fq.append([i * R + j, i * R + (j + 1) % R, (i + 1) * R + (j + 1) % R, (i + 1) * R + j])
        Fq += [[3, 2, 1, 0], [(m - 1) * R + 0, (m - 1) * R + 1, (m - 1) * R + 2, (m - 1) * R + 3]]
        mesh_obj(f"Neon_{which}_{k}", P, np.array(Fq), mat)
    # the rail: 18 + 9 mm plywood, painted like the ceiling (the driver hides inside)
    prism(f"Board_{k}", M.board_outline(bd), 0.0, M.BOARD_T)

# room: ceiling at board top, floor, walls far away
CEIL = M.BOARD_T * S
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, CEIL))
c = bpy.context.object; c.name = "Ceiling"; c.data.materials.append(wall)
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -2.4))
c = bpy.context.object; c.name = "Floor"; c.data.materials.append(floor)
for (x, y, rz) in [(0, 3.2, 0), (0, -3.2, 0), (3.6, 0, 1), (-3.6, 0, 1)]:
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, -1.2))
    w = bpy.context.object
    w.scale = (8, 2.6, 1) if rz == 0 else (2.6, 8, 1)
    w.rotation_euler = (math.pi / 2, 0, 0) if rz == 0 else (0, math.pi / 2, 0)
    w.data.materials.append(floor)

world = bpy.data.worlds.new("W"); scn.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.022, 0.03, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

# ---------------------------------------------------------------- render setup
scn.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scn.cycles.device = "GPU"
except Exception as e:
    print("GPU not available", e)
scn.cycles.samples = 96 if QUICK else 384
scn.cycles.use_denoising = True
scn.cycles.max_bounces = 24
scn.cycles.diffuse_bounces = 14
scn.cycles.transmission_bounces = 16
scn.cycles.volume_bounces = 2
scn.render.resolution_x = 1000 if QUICK else 1800
scn.render.resolution_y = 600 if QUICK else 1080
scn.view_settings.view_transform = "AgX"
scn.view_settings.look = "AgX - Medium High Contrast"
scn.view_settings.exposure = 0.0


def camera(name, loc, target, lens=30, ortho=None):
    cam = bpy.data.cameras.new(name)
    if ortho:
        cam.type = "ORTHO"; cam.ortho_scale = ortho
    else:
        cam.lens = lens
    ob = bpy.data.objects.new(name, cam); scn.collection.objects.link(ob)
    ob.location = loc
    d = np.array(target) - np.array(loc)
    rot = math.atan2(d[1], d[0]) - math.pi / 2, math.atan2(math.hypot(d[0], d[1]), -d[2])
    ob.rotation_euler = (rot[1], 0, rot[0])
    if ortho:
        ob.rotation_euler = (math.pi, 0, 0)   # looking straight up
    return ob


VIEWSET = {
    # name: (location m, target m, lens, ortho)
    "below": ((0, 0, -1.8), (0, 0, 0), 30, 1.75),
    "side_low_045": ((0.25, -2.6, -0.45), (0.0, 0.0, -0.07), 30, None),
    "side_low_035_end": ((2.7, 0.55, -0.35), (0.0, 0.0, -0.07), 30, None),
    "side_low_060": ((-1.7, -2.0, -0.6), (0.05, 0.0, -0.08), 30, None),
    "hero": ((1.25, -1.55, -1.05), (0.0, 0.0, -0.08), 28, None),
}
outdir = os.path.join(ROOT, "renders")
os.makedirs(outdir, exist_ok=True)
for name, (loc, tgt, lens, ortho) in VIEWSET.items():
    if VIEWS and name not in VIEWS: continue
    scn.camera = camera(name, loc, tgt, lens, ortho)
    suffix = "" if COLOUR == "warm" else f"_{COLOUR}"
    scn.render.filepath = os.path.join(outdir, f"{name}{suffix}{'_quick' if QUICK else ''}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", scn.render.filepath)

if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "BOREALIS-Ceiling-Light.blend"))
