import bpy, bmesh, math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath="kit4.blend")
D=bpy.data
src=D.objects["Petal_x10"].data
mir=src.copy(); mir.name="Petal_R"
bm=bmesh.new(); bm.from_mesh(mir); bmesh.ops.scale(bm,vec=(-1,1,1),verts=bm.verts[:]); bmesh.ops.reverse_faces(bm,faces=bm.faces[:]); bm.to_mesh(mir); bm.free()
AS=D.collections["Mutant Kit v3 (assembled)"]
pet=[D.objects["v3_petal%d"%i] for i in range(10)]
for i,o in enumerate(pet):
    if i%2: o.data=mir
def bvh(me,M): return BVHTree.FromPolygons([M@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
static=[(o.name,bvh(o.data,o.matrix_world)) for o in AS.objects if o.name.startswith(("v3_planet","v3_cap","v3_plate","v3_cup"))]
H=D.objects["v3_cup"].matrix_world
A=(20+10)*1.5/2+0.2
res={}
for deg in range(-60,61,10):
    T=[]
    for i,o in enumerate(pet):
        a=2*math.pi*i/10; ax=H@Vector((A*math.cos(a),A*math.sin(a),0)); n=(H.to_3x3()@Vector((0,0,1))).normalized()
        Rz=Matrix.Translation(ax)@Matrix.Rotation(math.radians(deg),4,n)@Matrix.Translation(-ax)
        T.append(bvh(o.data,Rz@o.matrix_world))
    hits=[]
    for i in range(10):
        for j in range(i+1,10):
            if T[i].overlap(T[j]): hits.append((i,j))
        for nme,t in static:
            if nme in ("v3_planet%d"%i,"v3_cap%d"%i): continue
            if T[i].overlap(t): hits.append((i,nme))
    if hits: res[deg]=hits[:4]
print("COLL",res or "none")
