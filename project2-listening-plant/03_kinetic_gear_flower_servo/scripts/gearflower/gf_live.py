import bpy
EXPORT_DIR = __import__("os").path.join(__import__("os").path.dirname(bpy.data.filepath), "gear_flower_stl")
def _lc(lc):
    yield lc
    for ch in lc.children: yield from _lc(ch)
for lc in _lc(bpy.context.view_layer.layer_collection):
    if lc.name not in ("Scene Collection",): lc.hide_viewport = True
# Mutant Gear Flower - printable kinetic flower (units: mm, 1 BU = 1 mm)
# Sun gear (servo driven) + 6 planet gears, each carrying a flat mutant petal.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

D = bpy.data
COLL = "Gear Flower (print parts)"
EXPORT_DIR = globals().get("EXPORT_DIR", None)

# ---------------- dimensions ----------------
M = 2.0                    # gear module
ZS, ZP = 24, 12            # sun / planet teeth -> petals turn 2x servo angle
GT = 8.0                   # gear thickness
A = (ZS + ZP) * M / 2 + 0.25   # centre distance with print clearance
NP = 6                     # planets / petals
ZPL = 60.0                 # top of hub plate (above table)
PLATE_T = 4.0
BOSS_H = 0.6               # little washer under each gear
BASE_R = 56.0
WALL = 4.0
PIN_D, BORE_D = 5.0, 5.6
POST = 6.0                 # square post on planets
HOLE = 6.4                 # square hole in petals
PET_T = 3.6                # petal thickness
COLLAR_A, COLLAR_B = 1.0, 8.0
POST_H = 6.0
# SG90 / MG90S servo (shaft at origin, body along +X)
TAB_Z = ZPL + BOSS_H - 8.9     # underside of servo mounting tabs
SERVO_BODY_C = 5.35            # body centre offset from shaft
TAB_HOLES = 27.8

# ---------------- helpers ----------------
def coll():
    c = D.collections.get(COLL)
    if c:
        for o in list(c.objects):
            me = o.data; D.objects.remove(o, do_unlink=True)
            if me and me.users == 0:
                if isinstance(me, bpy.types.Mesh): D.meshes.remove(me)
                else: D.curves.remove(me)
    else:
        c = D.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    return c
C = coll()

def circle(r, n=64, cx=0, cy=0):
    return [(cx + r*math.cos(2*math.pi*i/n), cy + r*math.sin(2*math.pi*i/n)) for i in range(n)]
def square(s, cx=0, cy=0):
    h = s/2; return [(cx-h, cy-h), (cx+h, cy-h), (cx+h, cy+h), (cx-h, cy+h)]

def extrude(name, loops, h, z0=0.0):
    """loops[0] = outline, others = holes. Returns a mesh object (solid, merged)."""
    cu = D.curves.new(name + "_cu", 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = h/2; cu.resolution_u = 1
    for lp in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(lp)-1)
        for p, (x, y) in zip(sp.points, lp): p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    tmp = D.objects.new(name + "_tmp", cu); C.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = D.meshes.new_from_object(tmp.evaluated_get(dg))
    D.objects.remove(tmp, do_unlink=True); D.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, z0 + h/2))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); me.name = name
    ob = D.objects.new(name, me); C.objects.link(ob); return ob

def cyl(name, r, h, z0=0, x=0, y=0, n=48):
    return extrude(name, [circle(r, n, x, y)], h, z0)
def box(name, sx, sy, h, z0=0, x=0, y=0):
    return extrude(name, [[(x-sx/2, y-sy/2), (x+sx/2, y-sy/2), (x+sx/2, y+sy/2), (x-sx/2, y+sy/2)]], h, z0)

def boolean(target, others, op):
    for o in others:
        md = target.modifiers.new("b", 'BOOLEAN'); md.operation = op; md.solver = 'EXACT'; md.object = o
        dg = bpy.context.evaluated_depsgraph_get()
        me = D.meshes.new_from_object(target.evaluated_get(dg))
        target.modifiers.remove(md); old = target.data; target.data = me; D.meshes.remove(old)
        ome = o.data; D.objects.remove(o, do_unlink=True); D.meshes.remove(ome)
    bm = bmesh.new(); bm.from_mesh(target.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.01)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=0.01)
    bnd = [e for e in bm.edges if not e.is_manifold]
    if bnd: bmesh.ops.holes_fill(bm, edges=bnd)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(target.data); bm.free()
    target.data.name = target.name
    return target

# ---------------- involute gear outline ----------------
def gear_outline(Z, m=M, pa=math.radians(20), bl=0.3, nf=7):
    r = Z*m/2; rb = r*math.cos(pa); ra = r + m; rf = r - 1.25*m
    inv = lambda a: math.tan(a) - a
    def psi(rho):
        rho = max(rho, rb)
        return math.pi/(2*Z) - bl/(4*r) + inv(pa) - inv(math.acos(rb/rho))
    r0 = max(rb, rf); pts = []
    for k in range(Z):
        th = 2*math.pi*k/Z
        pts.append((rf*math.cos(th-psi(r0)), rf*math.sin(th-psi(r0))))
        rs = [r0 + (ra-r0)*i/nf for i in range(nf+1)]
        for rho in rs: a = th - psi(rho); pts.append((rho*math.cos(a), rho*math.sin(a)))
        for rho in reversed(rs): a = th + psi(rho); pts.append((rho*math.cos(a), rho*math.sin(a)))
        pts.append((rf*math.cos(th+psi(r0)), rf*math.sin(th+psi(r0))))
        a = th + math.pi/Z; pts.append((rf*math.cos(a), rf*math.sin(a)))
    return pts

# ---------------- mutant petal outline (flat) ----------------
# ---------------- build parts (each at print origin, flat on z=0) ----------------
parts = {}
# Sun gear: centre screw hole, cross recess underneath for the servo horn
sun = extrude("Sun_Gear", [gear_outline(ZS), circle(3.1, 32)], GT)
boolean(sun, [box("x1", 36, 7.6, 3.2, -0.2), box("x2", 7.6, 36, 3.2, -0.2), cyl("x3", 4.6, 4.2, -0.2)], 'DIFFERENCE')
parts["Sun_Gear"] = sun

def planet(name, collar):
    g = extrude(name, [gear_outline(ZP), circle(BORE_D/2, 32)], GT)
    col = cyl(name+"_c", 7.0, collar+0.3, GT-0.3)
    post = box(name+"_p", POST, POST, POST_H+0.3, GT+collar-0.3)
    boolean(g, [col, post], 'UNION'); return g
parts["Planet_A_x3"] = planet("Planet_A_x3", COLLAR_A)
parts["Planet_B_x3"] = planet("Planet_B_x3", COLLAR_B)

PETAL_DATA = {"P1_flame":[[[3.0,-7.5],[1.0,-7.9],[-0.4,-8.0],[-1.9,-7.8],[-3.2,-7.3],[-4.5,-6.6],[-5.7,-5.7],[-6.5,-4.6],[-7.3,-3.2],[-7.8,-2.0],[-8.0,-0.6],[-7.9,1.0],[-7.7,2.3],[-7.1,3.8],[-6.3,4.9],[-5.2,6.1],[-4.1,6.9],[-2.5,7.6],[-0.8,8.0],[1.0,7.9],[3.0,7.5],[8.3,7.8],[10.7,8.2],[15.3,9.4],[19.9,10.8],[24.4,12.3],[29.3,14.3],[37.5,18.1],[45.9,22.5],[54.8,27.7],[66.2,34.8],[71.5,37.8],[79.3,41.8],[93.6,48.4],[99.3,51.3],[105.0,54.4],[109.5,57.5],[109.8,57.6],[110.1,57.5],[111.7,56.2],[111.7,55.7],[109.2,50.6],[106.9,46.4],[104.8,42.8],[102.6,39.3],[100.2,35.8],[95.6,29.8],[90.5,24.3],[87.5,21.5],[85.0,19.2],[79.6,15.1],[73.9,11.5],[65.6,7.0],[56.9,3.0],[52.4,1.2],[47.9,-0.5],[43.3,-2.0],[39.3,-3.1],[31.1,-5.0],[23.5,-6.2],[18.0,-6.7],[11.0,-7.0]],[[52.2,15.4],[52.5,13.5],[52.7,13.1],[54.1,11.7],[55.1,11.2],[56.8,10.6],[59.3,10.1],[61.6,10.1],[64.4,10.5],[66.4,11.2],[68.6,12.4],[70.2,13.8],[71.5,15.4],[72.7,17.3],[73.5,19.7],[73.8,21.7],[73.8,22.9],[73.2,25.0],[71.3,26.7],[69.4,27.5],[67.6,27.9],[66.0,28.1],[63.9,28.0],[61.9,27.6],[60.1,27.0],[58.5,26.1],[57.1,25.0],[56.1,24.1],[54.9,22.5],[53.8,20.7],[53.1,19.2],[52.5,17.5]],[[14.9,1.1],[15.0,0.7],[15.6,0.2],[17.6,-0.7],[20.5,-1.3],[23.9,-1.7],[27.4,-1.8],[30.2,-1.6],[33.5,-1.1],[36.1,-0.4],[38.7,0.5],[41.1,1.7],[43.4,3.2],[45.1,4.5],[46.6,6.1],[47.9,8.0],[48.5,9.7],[48.4,11.3],[48.2,11.6],[47.1,12.6],[45.5,13.2],[43.3,13.6],[41.2,13.6],[38.6,13.4],[36.2,13.0],[33.8,12.4],[30.9,11.4],[28.1,10.2],[25.3,8.8],[22.0,6.9],[18.6,4.8],[16.3,3.1],[15.3,2.1]],[[3.2,-3.2],[3.2,3.2],[-3.2,3.2],[-3.2,-3.2]]],"P2_branch":[[[2.9,7.5],[15.5,6.8],[20.2,6.3],[26.2,5.5],[32.9,4.1],[39.4,2.4],[46.4,0.1],[52.6,-2.3],[60.6,-5.8],[62.7,-4.5],[65.2,-2.6],[67.4,-0.5],[69.1,1.4],[71.3,4.3],[73.2,7.6],[74.6,11.1],[75.4,14.4],[75.9,14.7],[77.7,14.5],[77.9,14.3],[78.0,13.8],[77.5,9.6],[76.7,6.2],[75.4,2.8],[74.2,0.3],[72.3,-2.8],[70.2,-5.7],[67.4,-8.7],[67.3,-8.9],[67.4,-9.3],[67.6,-9.6],[76.4,-14.7],[80.6,-17.7],[83.2,-19.7],[86.1,-22.2],[91.2,-27.3],[93.9,-30.2],[96.4,-33.3],[101.1,-39.8],[103.7,-43.8],[106.4,-48.4],[109.0,-53.2],[109.0,-53.8],[107.5,-55.1],[107.0,-55.2],[102.9,-52.7],[98.4,-50.4],[80.7,-42.8],[74.6,-39.9],[70.3,-37.7],[66.1,-35.4],[52.5,-26.9],[42.8,-21.3],[34.6,-17.0],[27.2,-13.6],[22.9,-12.0],[18.6,-10.5],[14.2,-9.2],[9.7,-8.1],[6.9,-7.8],[2.8,-7.5],[1.0,-7.9],[-0.8,-8.0],[-2.5,-7.6],[-4.1,-6.9],[-5.4,-5.9],[-6.4,-4.8],[-7.1,-3.6],[-7.7,-2.1],[-8.0,-0.6],[-7.9,1.0],[-7.6,2.5],[-7.0,4.0],[-6.1,5.2],[-5.1,6.2],[-3.8,7.1],[-2.3,7.7],[-1.2,7.9],[0.2,8.0],[1.6,7.8]],[[14.5,-1.3],[14.9,-2.0],[17.0,-3.4],[33.7,-12.7],[41.1,-16.5],[47.6,-19.4],[51.1,-20.7],[54.6,-21.8],[57.7,-22.5],[60.3,-23.0],[62.3,-23.1],[64.5,-23.1],[65.4,-22.8],[66.3,-22.3],[66.5,-21.9],[66.6,-20.5],[66.1,-19.2],[65.4,-17.9],[63.4,-15.1],[60.6,-12.3],[57.6,-9.7],[53.9,-7.2],[50.4,-5.3],[46.3,-3.4],[42.0,-1.9],[37.5,-0.7],[33.0,0.1],[28.3,0.6],[23.0,0.7],[18.4,0.3],[16.4,-0.0],[15.1,-0.4],[14.7,-0.8]],[[3.2,-3.2],[3.2,3.2],[-3.2,3.2],[-3.2,-3.2]]],"P3_saw":[[[2.6,7.6],[8.1,7.9],[10.3,8.4],[16.5,10.5],[23.1,13.3],[28.0,15.8],[30.6,19.8],[31.0,19.8],[31.4,19.6],[31.6,18.7],[31.8,18.5],[32.2,18.3],[32.6,18.5],[34.6,22.0],[34.9,22.2],[35.3,22.3],[35.6,22.1],[35.9,21.2],[36.1,20.9],[36.5,20.8],[36.8,21.0],[38.8,24.6],[39.0,24.8],[39.3,24.9],[39.7,24.8],[40.0,23.8],[40.3,23.6],[40.7,23.5],[41.1,23.7],[41.3,24.0],[42.9,27.3],[43.1,27.6],[43.4,27.7],[43.8,27.5],[44.2,26.6],[44.5,26.3],[44.9,26.3],[45.4,26.6],[45.6,26.9],[47.0,30.2],[47.2,30.4],[47.6,30.5],[47.9,30.4],[48.4,29.5],[48.7,29.2],[49.1,29.2],[49.7,29.6],[49.9,29.9],[51.2,33.2],[51.4,33.4],[51.8,33.5],[52.0,33.4],[52.6,32.3],[53.0,32.1],[53.3,32.2],[60.1,36.8],[67.4,40.8],[75.5,44.7],[93.3,52.4],[98.2,54.9],[101.6,57.0],[101.9,57.0],[102.2,56.9],[103.7,55.5],[103.7,55.0],[99.6,47.5],[96.6,42.5],[93.7,38.2],[90.7,34.0],[87.6,30.0],[84.2,26.1],[81.2,23.0],[78.1,19.9],[75.2,17.5],[72.3,15.2],[69.7,13.4],[64.9,10.4],[60.6,7.8],[56.1,5.4],[52.0,3.4],[45.5,0.5],[39.3,-1.8],[32.9,-3.7],[27.1,-5.1],[23.2,-5.8],[19.2,-6.3],[15.2,-6.7],[10.6,-6.9],[6.6,-7.3],[2.9,-7.5],[1.7,-7.8],[0.6,-8.0],[-1.0,-7.9],[-2.7,-7.5],[-4.1,-6.9],[-5.4,-5.9],[-6.4,-4.8],[-7.2,-3.4],[-7.8,-2.0],[-8.0,-0.4],[-7.9,1.2],[-7.5,2.7],[-6.9,4.1],[-5.9,5.4],[-4.8,6.4],[-3.4,7.2],[-2.0,7.8],[-0.4,8.0],[1.2,7.9]],[[39.7,12.0],[40.0,10.1],[41.3,8.7],[42.4,8.1],[44.1,7.4],[46.4,7.0],[49.3,6.9],[52.0,7.4],[54.4,8.2],[56.0,9.2],[57.9,10.9],[59.1,12.5],[60.1,14.4],[60.8,16.6],[61.0,18.5],[61.0,19.8],[60.3,21.9],[58.4,23.6],[56.5,24.4],[54.8,24.8],[52.6,25.0],[50.6,24.8],[48.8,24.4],[47.2,23.8],[45.7,22.8],[44.4,21.7],[43.2,20.4],[42.1,18.8],[41.1,17.0],[40.2,14.9],[39.8,13.1]],[[13.9,1.2],[14.6,0.2],[15.4,-0.4],[17.4,-1.2],[20.1,-1.8],[22.2,-2.1],[24.8,-2.1],[26.8,-1.8],[28.6,-1.3],[30.4,-0.6],[32.1,0.3],[33.6,1.6],[34.6,2.6],[35.4,3.9],[36.1,5.4],[36.3,6.5],[36.2,8.2],[34.8,9.7],[33.3,10.5],[31.8,10.9],[30.4,11.1],[28.6,11.1],[26.8,10.9],[25.2,10.5],[23.6,9.9],[21.6,8.9],[18.1,6.4],[16.1,4.7],[14.7,3.2],[14.2,2.4]],[[3.2,-3.2],[3.2,3.2],[-3.2,3.2],[-3.2,-3.2]]],"P4_twin":[[[3.0,-7.5],[1.0,-7.9],[-0.6,-8.0],[-2.0,-7.8],[-3.4,-7.2],[-4.6,-6.5],[-5.8,-5.5],[-6.8,-4.3],[-7.4,-3.1],[-7.8,-1.6],[-8.0,-0.2],[-7.9,1.4],[-7.5,2.9],[-6.8,4.3],[-5.9,5.4],[-4.8,6.4],[-3.4,7.2],[-2.0,7.8],[-0.4,8.0],[1.2,7.9],[2.8,7.5],[8.9,7.8],[14.4,9.0],[19.8,10.4],[25.8,12.1],[46.2,18.9],[54.4,21.4],[59.2,22.6],[63.6,23.6],[66.8,24.2],[70.1,24.6],[73.5,24.8],[76.9,24.7],[80.4,24.4],[83.8,23.9],[87.3,23.1],[90.7,22.1],[94.0,20.8],[96.6,19.5],[99.7,17.7],[102.0,16.1],[104.8,13.9],[106.8,12.0],[108.7,9.9],[110.8,7.2],[112.5,4.4],[113.9,1.8],[113.7,1.2],[112.3,0.1],[111.9,0.0],[110.0,1.1],[107.9,2.1],[105.8,2.9],[103.1,3.7],[100.4,4.1],[97.8,4.4],[95.1,4.4],[92.0,4.3],[86.3,3.5],[85.9,3.2],[85.8,2.8],[86.1,2.4],[87.8,1.6],[89.9,0.7],[92.1,0.0],[95.9,-0.7],[99.6,-1.0],[99.8,-1.2],[100.0,-1.5],[100.1,-3.0],[99.9,-3.4],[99.6,-3.6],[97.6,-3.8],[94.5,-3.9],[91.9,-3.7],[88.8,-3.1],[86.3,-2.5],[83.3,-1.4],[80.4,-0.1],[76.9,1.8],[63.0,-0.7],[44.2,-4.3],[33.3,-5.9],[27.0,-6.6],[21.4,-7.0],[15.7,-7.2],[10.0,-7.1]],[[15.0,0.9],[15.1,0.5],[15.6,0.0],[16.8,-0.4],[18.6,-0.9],[23.0,-1.7],[27.4,-2.1],[31.8,-2.2],[36.1,-2.1],[40.4,-1.6],[43.9,-0.9],[48.0,0.1],[51.3,1.3],[54.6,2.8],[57.7,4.6],[60.8,6.8],[62.7,8.7],[63.7,10.1],[63.9,11.6],[63.1,12.8],[61.7,13.7],[59.1,14.6],[56.5,15.1],[53.3,15.3],[50.2,15.2],[47.2,14.9],[43.7,14.3],[40.3,13.4],[36.4,12.1],[32.6,10.6],[28.3,8.7],[21.8,5.5],[17.5,3.2],[15.4,1.8],[15.0,1.2]],[[3.2,-3.2],[3.2,3.2],[-3.2,3.2],[-3.2,-3.2]]],"P5_eyes":[[[2.8,-7.5],[1.2,-7.9],[-0.2,-8.0],[-1.8,-7.8],[-3.2,-7.3],[-4.6,-6.5],[-5.8,-5.5],[-6.8,-4.3],[-7.5,-2.9],[-7.9,-1.4],[-8.0,0.2],[-7.8,1.8],[-7.3,3.2],[-6.5,4.6],[-5.5,5.8],[-4.3,6.8],[-2.9,7.5],[-1.4,7.9],[0.0,8.0],[1.4,7.9],[2.9,7.5],[10.5,7.3],[21.7,7.6],[33.5,7.4],[44.5,6.8],[69.0,4.9],[82.7,4.3],[95.3,3.5],[100.3,3.3],[106.1,3.4],[111.5,4.1],[113.9,4.7],[116.3,5.4],[118.6,6.3],[120.7,7.3],[121.2,7.1],[122.5,5.9],[122.7,5.5],[122.6,5.2],[119.9,0.9],[117.8,-2.0],[115.9,-4.2],[113.9,-6.3],[111.7,-8.3],[109.4,-10.2],[106.9,-12.0],[104.4,-13.6],[101.8,-15.0],[99.1,-16.3],[96.3,-17.4],[93.5,-18.3],[90.7,-19.1],[87.8,-19.7],[84.2,-20.2],[79.2,-20.5],[74.3,-20.4],[68.1,-19.9],[62.1,-19.1],[56.2,-18.1],[49.2,-16.6],[25.4,-10.9],[15.2,-8.7],[9.7,-7.7]],[[59.7,-6.7],[60.1,-9.3],[61.0,-11.6],[62.1,-13.2],[63.3,-14.5],[64.6,-15.4],[66.4,-16.3],[67.7,-16.5],[69.2,-16.4],[71.1,-15.8],[72.6,-15.0],[73.9,-13.8],[75.3,-12.1],[76.0,-10.8],[76.7,-8.1],[76.2,-5.1],[75.6,-3.8],[74.5,-2.0],[73.4,-0.7],[72.2,0.4],[70.6,1.2],[69.3,1.5],[67.6,1.5],[66.3,1.1],[65.0,0.4],[63.6,-0.6],[62.2,-1.9],[60.7,-3.9]],[[37.2,-3.3],[37.5,-5.3],[38.0,-6.3],[39.0,-8.0],[40.1,-9.2],[41.2,-10.3],[42.9,-11.5],[44.2,-12.0],[45.9,-12.4],[47.3,-12.5],[49.2,-12.1],[50.7,-11.5],[52.0,-10.7],[53.5,-9.3],[54.3,-8.3],[55.3,-5.9],[55.0,-3.2],[54.1,-1.2],[53.1,0.2],[52.0,1.4],[50.8,2.2],[49.6,2.8],[47.8,3.2],[46.5,3.3],[44.5,3.0],[42.5,2.3],[41.1,1.5],[39.6,0.4],[38.2,-1.1],[37.3,-2.9]],[[13.4,-0.6],[13.8,-1.8],[14.4,-2.5],[15.6,-3.5],[17.4,-4.7],[19.1,-5.7],[20.9,-6.5],[22.7,-6.9],[24.0,-7.1],[25.8,-7.1],[27.1,-6.9],[28.5,-6.6],[29.8,-6.0],[31.1,-5.0],[31.9,-4.3],[32.8,-2.5],[32.4,-0.4],[31.4,1.1],[30.3,2.1],[29.0,3.0],[27.8,3.6],[26.5,4.0],[24.7,4.3],[23.3,4.3],[21.4,4.2],[19.4,3.7],[17.4,3.0],[15.4,1.9],[14.1,1.0],[13.5,-0.1]],[[3.2,-3.2],[3.2,3.2],[-3.2,3.2],[-3.2,-3.2]]],"P6_claw":[[[2.8,7.5],[9.1,7.5],[27.1,9.9],[40.2,11.1],[40.5,11.4],[40.8,11.9],[41.9,14.5],[42.6,16.7],[43.0,18.5],[43.4,22.2],[43.3,24.1],[43.1,26.6],[43.5,27.0],[45.0,27.4],[45.4,27.3],[45.7,27.0],[46.3,25.0],[46.6,22.9],[46.9,20.7],[46.9,18.6],[46.8,16.4],[46.0,12.0],[46.1,11.7],[46.3,11.4],[46.6,11.3],[54.8,11.2],[61.0,10.6],[66.0,9.9],[71.0,8.5],[73.5,7.7],[76.6,6.3],[81.3,3.8],[83.6,2.3],[85.8,0.6],[88.0,-1.1],[90.0,-3.0],[92.8,-6.1],[94.8,-8.9],[97.0,-12.5],[98.5,-15.6],[99.7,-18.7],[100.7,-22.6],[101.2,-26.4],[101.2,-29.9],[100.8,-30.3],[99.0,-30.7],[98.7,-30.6],[97.1,-28.4],[95.3,-26.4],[93.3,-24.7],[90.8,-23.0],[88.1,-21.5],[85.3,-20.4],[82.1,-19.3],[78.5,-18.4],[73.9,-17.5],[63.2,-15.8],[52.6,-13.8],[52.3,-13.8],[52.1,-14.0],[51.8,-14.9],[51.3,-15.1],[48.6,-13.1],[48.0,-13.0],[47.4,-13.1],[47.2,-14.1],[46.9,-14.3],[46.6,-14.3],[43.8,-12.4],[43.2,-12.2],[42.6,-12.4],[42.4,-13.4],[42.2,-13.6],[41.8,-13.7],[38.8,-11.6],[38.3,-11.5],[37.9,-11.6],[37.7,-11.8],[37.6,-12.5],[37.5,-12.9],[36.9,-13.0],[33.7,-10.9],[33.3,-10.8],[33.0,-10.9],[32.7,-11.1],[32.7,-11.9],[32.6,-12.2],[32.3,-12.4],[32.0,-12.4],[28.4,-10.2],[9.1,-7.5],[2.9,-7.5],[1.4,-7.9],[-0.0,-8.0],[-1.6,-7.8],[-2.9,-7.5],[-4.3,-6.8],[-5.5,-5.8],[-6.5,-4.6],[-7.3,-3.2],[-7.8,-1.8],[-8.0,-0.2],[-7.9,1.4],[-7.5,2.9],[-6.8,4.3],[-5.8,5.5],[-4.6,6.5],[-3.2,7.3],[-1.8,7.8],[-0.2,8.0],[1.4,7.9]],[[14.2,-0.0],[14.7,-0.9],[16.3,-2.0],[19.7,-3.5],[24.2,-5.2],[28.1,-6.3],[31.4,-7.2],[34.7,-7.7],[38.0,-8.0],[41.3,-8.0],[44.0,-7.7],[46.8,-7.1],[49.0,-6.4],[51.3,-5.3],[53.1,-4.2],[54.3,-3.0],[55.1,-1.4],[54.7,0.3],[53.8,1.7],[52.2,3.2],[50.0,4.6],[47.7,5.7],[44.9,6.7],[42.0,7.2],[38.5,7.5],[35.6,7.5],[32.2,7.1],[28.8,6.4],[24.8,5.3],[20.3,3.8],[16.9,2.3],[14.7,1.0],[14.3,0.3]],[[3.2,-3.2],[3.2,3.2],[-3.2,3.2],[-3.2,-3.2]]]}
for nm, loops in PETAL_DATA.items():
    parts["Petal_"+nm] = extrude("Petal_"+nm, [[tuple(p) for p in lp] for lp in loops], PET_T)

# Hub plate: sits on the base rim, holds the 6 planet pins
pl = extrude("Hub_Plate", [circle(BASE_R, 128), circle(20, 64)] +
             [circle(1.75, 20, (BASE_R-WALL/2)*math.cos(a), (BASE_R-WALL/2)*math.sin(a)) for a in (math.radians(90), math.radians(210), math.radians(330))], PLATE_T)
adds = []
for i in range(NP):
    a = 2*math.pi*i/NP; x, y = A*math.cos(a), A*math.sin(a)
    adds.append(cyl("b%d" % i, 4.5, BOSS_H+0.3, PLATE_T-0.3, x, y, 32))
    adds.append(cyl("p%d" % i, PIN_D/2, 7.6+0.3, PLATE_T-0.3, x, y, 24))
boolean(pl, adds, 'UNION'); parts["Hub_Plate"] = pl

# Base cup with servo mount, cable notch and 3 locating pegs
BASE_H = ZPL - PLATE_T
cup = extrude("Base_Cup", [circle(BASE_R, 128), circle(BASE_R-WALL, 128)], BASE_H - 3, 3)
floor_ = cyl("fl", BASE_R, 3.3, 0, n=128)
posts = [box("s1", 4.5, 14, TAB_Z-3+0.3, 2.7, SERVO_BODY_C-TAB_HOLES/2, 0),
         box("s2", 4.5, 14, TAB_Z-3+0.3, 2.7, SERVO_BODY_C+TAB_HOLES/2, 0)]
pegs = [cyl("pg%d" % k, 1.5, 4.3, BASE_H-0.3, (BASE_R-WALL/2)*math.cos(a), (BASE_R-WALL/2)*math.sin(a), 20)
        for k, a in enumerate((math.radians(90), math.radians(210), math.radians(330)))]
boolean(cup, [floor_] + posts + pegs, 'UNION')
boolean(cup, [box("notch", 16, 14, 12, -1, 0, -BASE_R+2),
              cyl("h1", 0.9, 9, TAB_Z-8, SERVO_BODY_C-TAB_HOLES/2, 0, 16),
              cyl("h2", 0.9, 9, TAB_Z-8, SERVO_BODY_C+TAB_HOLES/2, 0, 16)], 'DIFFERENCE')
parts["Base_Cup"] = cup

# Centre "eye" that sits on the sun gear and turns the opposite way to the petals
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=19, matrix=Matrix.Diagonal((1, 1, 0.55, 1)))
bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
cut = [e for e in bm.edges if not e.is_manifold]; bmesh.ops.holes_fill(bm, edges=cut)
for v in bm.verts:       # iris rings + dented pupil
    r = math.hypot(v.co.x, v.co.y)
    if v.co.z > 0.5:
        v.co.z += 0.7*math.sin(r*1.4) * (1 if r > 7 else 0)
        if r < 7: v.co.z -= (7-r)*0.6
me = D.meshes.new("Centre_Eye"); bm.to_mesh(me); bm.free()
eye = D.objects.new("Centre_Eye", me); C.objects.link(eye)
parts["Centre_Eye"] = eye

# ---------------- checks ----------------
def check(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold); vol = bm.calc_volume(); bm.free()
    return nm, round(abs(vol)/1000, 2)
report = {k: check(o) for k, o in parts.items()}

# ---------------- export ----------------
if EXPORT_DIR:
    os.makedirs(EXPORT_DIR, exist_ok=True)
    for k, o in parts.items():
        for x in bpy.context.view_layer.objects: x.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.wm.stl_export(filepath=os.path.join(EXPORT_DIR, k + ".stl"), export_selected_objects=True, global_scale=1.0)

# ---------------- assembled preview (instances placed in place) ----------------
AC = "Gear Flower (assembled view)"
ac = D.collections.get(AC)
if ac:
    for o in list(ac.objects): D.objects.remove(o, do_unlink=True)
else:
    ac = D.collections.new(AC); bpy.context.scene.collection.children.link(ac)
def place(src, mat, name):
    o = D.objects.new(name, src.data); o.matrix_world = mat; ac.objects.link(o); return o
place(parts["Base_Cup"], Matrix(), "asm_base")
place(parts["Hub_Plate"], Matrix.Translation((0, 0, ZPL-PLATE_T)), "asm_plate")
place(parts["Sun_Gear"], Matrix.Translation((0, 0, ZPL+BOSS_H)), "asm_sun")
place(parts["Centre_Eye"], Matrix.Translation((0, 0, ZPL+BOSS_H+GT+0.2)), "asm_eye")
pet_list = [parts["Petal_"+nm] for nm in PETAL_DATA]
ASM = []
for i in range(NP):
    a = 2*math.pi*i/NP; base = Vector((A*math.cos(a), A*math.sin(a), ZPL+BOSS_H))
    src = parts["Planet_A_x3"] if i % 2 == 0 else parts["Planet_B_x3"]
    rot = Matrix.Rotation(a + math.radians(15), 4, 'Z')
    place(src, Matrix.Translation(base) @ rot, "asm_planet%d" % i)
    pz = GT + (COLLAR_A if i % 2 == 0 else COLLAR_B)
    po = place(pet_list[i], Matrix.Translation(base + Vector((0, 0, pz))) @ Matrix.Rotation(a, 4, 'Z'), "asm_petal%d" % i)
    ASM.append((po, base, a, i % 2))
for x in C.objects: x.hide_set(True) if False else None
result_report = report

for lc in _lc(bpy.context.view_layer.layer_collection):
    if lc.name == "Gear Flower (assembled view)": lc.hide_viewport = False
    if lc.name == "Gear Flower (print parts)": lc.hide_viewport = True
# lay the print parts out on a grid so they can be seen separately if unhidden
x = 0
for k, o in parts.items():
    o.location = (x, 260, 0); x += 140
result = {"parts": {k: {"non_manifold": v[0], "cm3": v[1]} for k, v in report.items()}, "export_dir": EXPORT_DIR, "files": sorted(__import__("os").listdir(EXPORT_DIR))}
