# Stage 1: rebuild the mutant plant (final edited version), then cut it into a printable kit.
# Works in design units; K converts to mm at the end.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
exec(open(PLANT_SRC).read())          # base, stem, veins, mouths, fronds (original p2 build)
D = bpy.data
K = 6.5                                # mm per design unit -> plant ~30 cm with the head
PIN_R = 1.0 / K                        # 2.0 mm holes for 1.75 mm filament pins
def obj(n): return D.objects[n]
def replace_mesh(name, bm):
    ob = obj(name); old = ob.data; me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in old.materials: me.materials.append(m)
    ob.data = me; D.meshes.remove(old); return ob

# ---------- edits made later in the user's Blender ----------
def beadr(t): return 2.35 - 0.85 * t
bm = bmesh.new(); pup = bmesh.new(); NL = 30
EYES = {7: Vector((0.5, -1, 0.1)), 15: Vector((-0.55, -1, 0.05)), 21: Vector((0.45, -1, 0.15))}
PEARL_Z = []
for i in range(NL):
    t = i / (NL - 1); c = sp(t) + Vector((0.12 * math.cos(i * 2.3), 0.1 * math.sin(i * 2.3), 0))
    r = beadr(t) * (0.95 + 0.08 * math.sin(i * 1.9))
    if i in EYES: r *= 1.25
    PEARL_Z.append((c.z, r, c.copy()))
    vs = sph(bm, c, r, sc=(1, 1, 0.75))
    if i in EYES:
        e = EYES[i].normalized(); ca = math.cos(0.8)
        for v in vs:
            d = v.co - c; dn = d.normalized(); cs = dn.dot(e)
            if cs > ca:
                k = (cs - ca) / (1 - ca); v.co = c + dn * d.length * (1 - 0.38 * k)
        sph(pup, c + e * r * 0.6, r * 0.3, seg=16, ring=10)
replace_mesh("Stem_Pearls", bm); replace_mesh("Stem_Pupils", pup)
core_pts = [Vector((0, 0, 0.3))] + spine
bm, _ = tube_bm(core_pts, lambda t: (1.55 - 0.5 * t, 1.55 - 0.5 * t), nring=16)
mk("Stem_Core", bm, M_PORC, subd=0)
random.seed(7); bm = bmesh.new()
for j in range(5):
    ph = j * 2 * math.pi / 5; top = random.uniform(11, 21); pts = []; N = 160
    for k in range(N + 1):
        t = k / N; z = 0.9 + t * (top - 0.9); c = sp((z - 0.9) / 29.6); br = beadr(z / 30)
        R = br * 0.85 + 1.4 * abs(math.sin(math.pi * t * 2.0 + ph * 0.3)) * (1 - t)
        a = ph + t * (1.3 + 0.15 * j) * 2 * math.pi
        pts.append(Vector((c.x + math.cos(a) * R, c.y + math.sin(a) * R * 0.9, z)))
    pts[0] = Vector((math.cos(ph) * 3.8, math.sin(ph) * 3.8, 0.7))
    tube_bm(pts, lambda t: (0.34, 0.34), nring=10, bm=bm)
replace_mesh("Veins", bm)
# base: wide splash, scaled so the whole base fits a 100 mm bed at K
BF = 0.63
for n in ("Base_Pad", "Base_Puddle", "Base_Crown"):
    obj(n).matrix_world = Matrix.Diagonal((1.5 * BF, 1.5 * BF, 1.2, 1)) @ obj(n).matrix_world
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=128, radius1=9.6 * BF, radius2=9.1 * BF, depth=1.1, matrix=Matrix.Translation((0, 0, 0.35)))
mk("Base_Plate", bm, M_BLOOD, subd=0)
# tongues inside the flytrap mouths
dg = bpy.context.evaluated_depsgraph_get()
for k in ("L", "R", "S"):
    lobe = obj("Mouth_" + k); eo = lobe.evaluated_get(dg); me = eo.to_mesh()
    pts = [lobe.matrix_world @ v.co for v in me.vertices]; eo.to_mesh_clear()
    c = sum(pts, Vector()) / len(pts); bm = bmesh.new()
    for p in pts: bm.verts.new(c + (p - c) * 0.8)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    mk("Mouth_%s_Tongue" % k, bm, M_PORC, subd=0)

# ---------- new neck: from the top pearl to the gear head (axis HN) ----------
top = sp(1.0)
NECK_END = top + Vector((0, 0, 1.0)) + HN * 2.4
neck_path = catmull([top - Vector((0, 0, 1.5)), top, top + Vector((0, 0, 1.0)), NECK_END], 24)
bm, _ = tube_bm(neck_path, lambda t: (1.05, 1.05), nring=20)
mk("New_Neck", bm, M_PORC, subd=0)
SPIGOT_R = 6.0 / K; SPIGOT_L = 10.0 / K       # plugs into the head cup

# ---------- helpers: evaluated mesh of a set of objects -> one bmesh ----------
def gather(names):
    dg = bpy.context.evaluated_depsgraph_get(); out = bmesh.new()
    for n in names:
        ob = obj(n); eo = ob.evaluated_get(dg); me = eo.to_mesh()
        t = bmesh.new(); t.from_mesh(me); t.transform(ob.matrix_world)
        m2 = D.meshes.new("tmp"); t.to_mesh(m2); t.free(); out.from_mesh(m2); D.meshes.remove(m2); eo.to_mesh_clear()
    return out
def voxel(bm, vs=0.045, keep_min=2000):
    me = D.meshes.new("vx"); bm.to_mesh(me); bm.free(); ob = D.objects.new("vx", me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("r", 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = vs
    dg = bpy.context.evaluated_depsgraph_get(); m2 = D.meshes.new_from_object(ob.evaluated_get(dg))
    D.objects.remove(ob, do_unlink=True); D.meshes.remove(me)
    out = bmesh.new(); out.from_mesh(m2); D.meshes.remove(m2)
    drop_small(out, keep_min); return out
def islands(bm):
    bm.verts.ensure_lookup_table(); seen = set(); res = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        st = [v0]; seen.add(v0.index); vs = [v0]
        while st:
            v = st.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w); vs.append(w)
        res.append(vs)
    return res
def drop_small(bm, keep_min):
    isl = islands(bm)
    bmesh.ops.delete(bm, geom=[v for i in isl if len(i) < keep_min for v in i], context='VERTS')
def cut(bm, co, no, keep_positive=True):
    """cut a closed mesh with a plane and cap it"""
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no,
                               clear_inner=keep_positive, clear_outer=not keep_positive)
    edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges: bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm
def copy_bm(bm):
    me = D.meshes.new("c"); bm.to_mesh(me); out = bmesh.new(); out.from_mesh(me); D.meshes.remove(me); return out
def bm_to_obj(name, bm, coll):
    me = D.meshes.new(name); bm.to_mesh(me); bm.free(); ob = D.objects.new(name, me); coll.objects.link(ob); return ob

STEM_SET = ["Stem_Pearls", "Stem_Pupils", "Stem_Core", "Veins", "New_Neck"]
stem_bvh_bm = voxel(gather(["Stem_Pearls", "Stem_Core", "Veins"]), 0.08, 3000)   # one closed outer surface
stem_bvh = BVHTree.FromBMesh(stem_bvh_bm)
def inside_stem(p):
    loc, nrm, idx, d = stem_bvh.find_nearest(p)
    return loc is not None and (p - loc).dot(nrm) < 0
def exit_point(path):
    """first point along a path (starting inside the stem) that is clearly outside it"""
    for i, p in enumerate(path):
        if not inside_stem(p):
            j = min(i + 3, len(path) - 2)
            return path[j], (path[j + 1] - path[j - 1]).normalized()
    return path[len(path) // 2], (path[-1] - path[0]).normalized()

# ---------- mouths and fronds become separate parts joined with a pin ----------
JOINTS = {}           # name -> (point, direction) in design units
MOUTHS = {"L": (Vector((-6.4, -2.6, 12.0)), Vector((-0.8, -1, 0.35)), 2.1, 0.33),
          "R": (Vector((6.6, -2.4, 18.5)), Vector((0.8, -1, 0.4)), 2.0, 0.52),
          "S": (Vector((-5.2, -2.4, 25.8)), Vector((-0.7, -1, 0.6)), 1.5, 0.80)}
for k, (pos, fwd, size, st) in MOUTHS.items():
    hinge = pos - fwd.normalized() * 0.3; c = sp(st); mid = (c + hinge) / 2 + Vector((0, -0.5, 1.2))
    JOINTS["Mouth_" + k] = exit_point(catmull([c, mid, hinge], 60))
FRONDS = {"Frond_L": [(-0.6, 0, 15), (-4, -0.6, 17.5), (-7.5, -1.0, 21.5), (-9.5, -1.2, 26)],
          "Frond_R": [(0.6, 0, 19.5), (4, -0.6, 22), (7, -1.0, 26), (9, -1.2, 30)]}
for n, ctrl in FRONDS.items():
    JOINTS[n] = exit_point(catmull([Vector(c) for c in ctrl], 60))
    p, d = JOINTS[n]           # a round boss around the joint so the thin blade can take a pin
    bm = bmesh.new(); Mx = frame_yz(d.orthogonal(), d, p)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=3.2 / K, radius2=2.6 / K, depth=9.0 / K, matrix=Mx)
    mk(n + "_Boss", bm, M_PORC, subd=0)

PARTS = {}            # name -> bmesh (design units)
stubs = []
for k in MOUTHS:
    names = ["Mouth_" + k, "Mouth_%s_Cilia" % k, "Mouth_%s_Teeth" % k, "Mouth_%s_Hinge" % k, "Mouth_%s_Tongue" % k, "Mouth_%s_Stalk" % k]
    full = voxel(gather(names), 0.035, 500)
    p, d = JOINTS["Mouth_" + k]
    stubs.append(cut(copy_bm(full), p, d, keep_positive=False))
    PARTS["Mouth_" + k] = cut(full, p, d, keep_positive=True)
for n in FRONDS:
    full = voxel(gather([n, n + "_Boss"]), 0.035, 500)
    p, d = JOINTS[n]
    stubs.append(cut(copy_bm(full), p, d, keep_positive=False))
    PARTS[n] = cut(full, p, d, keep_positive=True)

# ---------- stem + base, sliced into three pieces at pearl centres ----------
allb = gather(STEM_SET + ["Base_Pad", "Base_Puddle", "Base_Crown", "Base_Plate"])
for s in stubs:
    me = D.meshes.new("s"); s.to_mesh(me); allb.from_mesh(me); D.meshes.remove(me)
# spigot on the neck end (plugs into the head cup)
Mx = frame_yz(HN.orthogonal(), HN, NECK_END + HN * (SPIGOT_L / 2 - 0.15))
bmesh.ops.create_cone(allb, cap_ends=True, cap_tris=False, segments=40, radius1=SPIGOT_R, radius2=SPIGOT_R, depth=SPIGOT_L + 0.3, matrix=Mx)
stem = voxel(allb, 0.045, 3000)
cut(stem, (0, 0, 0.15), (0, 0, 1), True)                       # flat bottom
for v in stem.verts: v.co.z -= 0.15
def pearl_near(z):
    return min(PEARL_Z, key=lambda q: abs(q[0] - z))
Z1 = pearl_near(11.0)[0] - 0.15; Z2 = pearl_near(21.5)[0] - 0.15
SLICES = [("Plant_1_Base", None, Z1), ("Plant_2_Middle", Z1, Z2), ("Plant_3_Top", Z2, None)]
for name, lo, hi in SLICES:
    b = copy_bm(stem)
    if lo is not None: cut(b, (0, 0, lo), (0, 0, 1), True)
    if hi is not None: cut(b, (0, 0, hi), (0, 0, 1), False)
    drop_small(b, 3000)
    PARTS[name] = b
CUTS = []
for z in (Z1, Z2):
    c = pearl_near(z + 0.15)[2]; CUTS.append((Vector((c.x, c.y, z)), pearl_near(z + 0.15)[1]))
